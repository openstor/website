+++
title = "存储桶复制设计"
description = "本文档说明服务端存储桶复制的设计方案，包括对象版本与元数据复制、删除标记与带版本删除的复制以及底层元数据格式。"
+++

本文档说明服务端存储桶复制的设计方案。如果你希望快速上手存储桶复制，建议先阅读[存储桶复制指南](/topics/zh-cn-bucket-replication/)。

## 概述

复制依赖于版本控制提供的不可变性，在已配置的源存储桶与复制目标之间同步对象。

### 对象版本与元数据的复制

如果某个对象匹配复制配置中设定的复制规则，在 PUT 操作完成时，`X-Amz-Replication-Status` 会首先被置为 `PENDING`，并将复制任务加入队列（除非配置了同步复制）。复制执行完成后，源对象版本上的元数据会根据复制是否成功更新为 `COMPLETED` 或 `FAILED`。目标端上的对象版本则显示 `X-Amz-Replication-Status` 为 `REPLICA`。

所有复制失败都会被每分钟运行一次的扫描器（scanner）捕获，每次扫描最多覆盖命名空间的十六分之一。标记为 `PENDING` 或 `FAILED` 的对象版本会被重新加入复制队列。

复制速度取决于集群负载、对象存储中的对象数量以及存储性能。此外，通过 `openstor-cli admin bucket remote add` 设置的任何带宽限制也会影响复制速度。用于复制的工作协程（worker）数量默认为 100。根据网络带宽和系统负载，可以通过 `openstor-cli admin config set alias api` 配置 `replication_workers` 来调整复制工作协程数量。OpenStor 暴露的 Prometheus 指标可用于规划资源分配与带宽管理，从而优化复制速度。

如果配置了同步复制，OpenStor 会在返回 PUT 对象响应之前立即尝试执行复制。如果复制目标处于宕机状态，`X-Amz-Replication-Status` 会被标记为 `FAILED`，并在扫描器再次运行时与目标重新同步。

源对象版本上的任何元数据变更（例如通过 `PutObjectTagging`、`PutObjectRetention`、`PutObjectLegalHold` 以及 `COPY` API 进行的元数据更新）都会以类似方式复制到目标版本，`X-Amz-Replication-Status` 同样会经历上述相同的状态流转。

上述内容说明的是针对源端新上传对象以及源对象版本元数据变更的单向复制（从源到目标）。如果配置了双活（active-active）复制，在目标端创建的新版本上传及元数据变更同样会反向同步回源端，并在源端标记为 `REPLICA`。默认情况下，AWS 和 OpenStor 都不会将状态为 `REPLICA` 的对象版本上的元数据变更同步回源端。这需要在复制配置中启用 [replica modification sync](https://aws.amazon.com/about-aws/whats-new/2020/12/amazon-s3-replication-adds-support-two-way-replication/)（副本修改同步）设置，但该功能在 OpenStor 中尚未提供。

在双活复制场景下，如果请求的对象或对象版本符合复制条件，且在某一站点缺失但存在于另一站点，则 `GET/HEAD` 操作会自动进行故障转移（failover）。这使得应用即使在两个站点尚未完全同步时，也能充分利用双向复制的能力。

### 删除标记与带版本删除的复制

使用 `openstor-cli replicate add` 配置复制规则时，可以通过设置 `--replicate delete,delete-marker` 来启用删除标记复制和带版本删除的复制。OpenStor 的实现基于 V2 复制配置，但进行了扩展：在复制配置中引入了 `DeleteMarkerReplication` 和 `DeleteReplication` 字段，以同时支持删除标记复制和带版本删除的复制。除非用户在添加复制规则时显式指定，否则这两项默认均为 `Disabled`。

与对象版本复制类似，当设置删除标记（即对对象执行不指定版本的 `openstor-cli rm`）时，删除标记复制在源端的 `X-Amz-Replication-Status` 也会经历从 `PENDING` 到 `COMPLETED` 或 `FAILED` 的状态流转。复制将删除标记同步到目标端后，目标端上的删除标记会显示 `X-Amz-Replication-Status` 为 `REPLICA`。针对特定删除标记版本执行 `HEAD/GET` 请求（例如 `openstor-cli stat --version-id dm-version-id`）时，响应头 `X-OpenStor-Replication-DeleteMarker-Status` 会返回删除标记的复制状态。

需要注意的是，如果在双活复制中启用了删除标记复制，当源端与目标端并发设置删除标记，或者其中一个/两个集群在复制事件同步完成前同时宕机时，可能会产生重复的删除标记。这是双活复制中允许将位于 `REPLICA` 状态对象版本上的删除标记同步回源端所带来的不可避免的副作用。

对于带版本删除（即通过对对象执行 `openstor-cli rm --version-id` 永久删除某个版本），复制实现会将被永久删除的对象版本标记为 `PENDING` purge（待清理），并在同步到目标端且确认目标版本已删除后，再从源端删除该版本。在同步完成之前，正在被删除的删除标记或对象版本仍会在 `openstor-cli ls --versions` 列举结果中可见。被标记为已删除的对象无法通过 `GET` 或 `HEAD` 请求访问，这类请求会返回 HTTP 状态码 `405`。源端带版本删除的复制状态可通过对相应删除标记版本 ID 或对象版本 ID 发起 `HEAD` 请求进行查询；如果复制尚未追平，响应中会返回附加响应头 `X-OpenStor-Replication-Delete-Status`，其值为 `PENDING` 或 `FAILED`。

请注意，同步复制（即在 `openstor-cli admin bucket remote add` 中使用 `--sync` 模式配置远程目标）并不适用于 `DELETE` 操作。源集群上正在被删除的版本需要维护状态，并确保该操作在源对象版本完成删除之前已镜像到目标集群。由于这一过程需要考虑目标集群的可用性，并且在批量 DELETE（multi DELETE）操作期间需要串行化同一对象不同版本上的并发 DELETE 操作，当前实现在同步模式和异步模式下均将 `DELETE` 操作放入队列处理。

当前不支持存量对象复制（existing object replication）、双向复制的副本修改同步（replica modification sync）以及多站点复制（multi site replication）。

### 用于复制的内部元数据

[版本控制](/topics/zh-cn-design-versioning/)所使用的 `xl.meta` 中包含用于对象、删除标记和带版本删除复制的附加元数据。

### 对象复制的元数据

```
...
    "MetaSys": {},
        "MetaUsr": {
          "X-Amz-Replication-Status": "COMPLETED",
          "content-type": "application/octet-stream",
          "etag": "8315e643ed6a5d7c9962fc0a8ef9c11f"
        },
        "PartASizes": [
          26
        ],
...
```

### 删除标记的附加复制元数据

```
{
      "DelObj": {
        "ID": "8+jguy20TOuzUCN2PTrESA==",
        "MTime": 1613601949645331516,
        "MetaSys": {
          "X-Amz-Replication-Status": "Q09NUExFVEVE"
        }
      },
      "Type": 2
    }
```

### 带版本删除的附加复制元数据

```
{
      "DelObj": {
        "ID": "8+jguy20TOuzUCN2PTrESA==",
        "MTime": 1613601949645331516,
        "MetaSys": {
          "purgestatus": "RkFJTEVE"
        }
      },
      "Type": 2
    }
```

## 进一步探索

- [OpenStor 存储桶版本控制实现](/topics/zh-cn-bucket-versioning/)
- [OpenStor 客户端快速入门指南](https://github.com/openstor/openstor-cli#readme)

+++
title = "Kubernetes Helm Chart"
description = "使用命名空间级 OpenStor Helm Chart 在 Kubernetes 上安装和运维 OpenStor：拓扑、服务器池、存储、TLS、域名访问、升级与迁移。"
+++

[OpenStor Charts](https://github.com/openstor/charts) 仓库为 OpenStor 服务端提供了命名空间级 Helm Chart。它部署一个 StatefulSet、一个用于提供稳定 Pod DNS 的 Headless Service、一个客户端 Service，以及一个可选的 PodDisruptionBudget。它不是 Kubernetes Operator，不定义任何 CRD，也不会创建存储桶、用户或策略。

## 前提条件

- Kubernetes 1.27 或更高版本（该 Chart 会设置 StatefulSet 的 `persistentVolumeClaimRetentionPolicy`）。
- 能够为每块硬盘动态供应一个 PersistentVolume 的 StorageClass。
- Helm 3 或更高版本。
- 包含 OpenStor 根凭据的 Secret。OpenStor 要求每个服务节点以及每次后续重启都使用相同的已保存凭据；该 Chart 绝不会自动生成或轮换根凭据。

```sh
kubectl create namespace openstor
kubectl -n openstor create secret generic openstor-root \
  --from-literal=OPENSTOR_ROOT_USER=openstor \
  --from-literal=OPENSTOR_ROOT_PASSWORD='change-me'
```

## 安装

从 OCI 镜像仓库安装：

```sh
helm install openstor oci://ghcr.io/openstor/charts/openstor \
  --namespace openstor \
  --set auth.existingSecret=openstor-root
```

从本地检出的 Chart 仓库安装：

```sh
helm install openstor ./charts/openstor \
  --namespace openstor \
  --set auth.existingSecret=openstor-root
```

默认配置会部署一个 4 节点分布式纠删码集群，每个节点挂载 1 块硬盘。容器镜像默认使用 `ghcr.io/openstor/openstor`，标签与 Chart 的 `appVersion` 一致；生产环境中请将 `image.tag` 固定为经过审核的发布标签或摘要（digest）。

## 拓扑

该 Chart 没有单独的 `single` 或 `distributed` 模式开关。OpenStor 服务端会根据端点参数自动推断部署类型，而 Chart 则根据以下三个配置值渲染端点参数：

| 配置项 | 含义 | 默认值 |
| --- | --- | --- |
| `server.replicas` | 每个服务器池的 Pod（节点）数 | `4` |
| `server.pools` | OpenStor 服务器池数量 | `1` |
| `server.drivesPerNode` | 每个 Pod 挂载的硬盘数 | `1` |

StatefulSet 共运行 `server.pools * server.replicas` 个 Pod。第 `i` 个服务器池拥有连续的 Pod 索引范围 `[i*replicas, (i+1)*replicas-1]`。

- `pools=1, replicas=1, drivesPerNode=1` 会渲染本地路径 `/data`（单节点 FS 模式）。
- 其他有效组合会为每个服务器池渲染一个端点参数：
  `http(s)://<release>-{begin...end}.<release>-headless.<namespace>.svc.<clusterDomain>:9000/data`，
  当 `drivesPerNode` 大于 1 时，路径为 `/data/{0...N-1}`。
- 每个纠删码服务器池都需要一个介于 4 到 16 块硬盘之间、且能整除 `replicas * drivesPerNode` 的纠删码集合大小。对于服务端无法初始化的组合，该 Chart 会在模板渲染阶段执行故障关闭（fail-closed）。
- `server.domain` 用于设置 `OPENSTOR_DOMAIN`，以启用虚拟主机风格的存储桶访问。对于不匹配已配置域名的主机头，路径风格访问仍可正常工作；详见[域名与虚拟主机访问](#domain-and-virtual-host-access)。

示例：4 节点，每节点 4 块硬盘：

```yaml
server:
  replicas: 4
  pools: 1
  drivesPerNode: 4
persistence:
  size: 2Ti
```

示例：2 个服务器池，每池 4 节点、每节点 2 块硬盘：

```yaml
server:
  replicas: 4
  pools: 2
  drivesPerNode: 2
persistence:
  size: 1Ti
```

## 服务器池与容量扩展

服务器池是 OpenStor 服务端的概念，而非 Kubernetes 可用区。已完成初始化的服务器池会在硬盘上记录其端点数量、顺序和硬盘布局。**切勿修改已有服务器池的 `server.replicas` 或 `server.drivesPerNode`。** 修改这些参数会改变纠删码集合布局，导致已有对象无法定位其分片。

要扩展容量，请在保持所有已有服务器池配置不变的前提下追加新服务器池，然后重启所有 Pod，使每个节点都获得完整且顺序一致的端点列表：

```yaml
server:
  replicas: 4
  pools: 2        # 服务器池 0：Pod 0..3，服务器池 1：Pod 4..7
  drivesPerNode: 4
```

新对象会按各服务器池的可用空间进行放置；已有对象不会被迁移，已有对象的冗余级别也不会改变。重启属于计划内维护操作，该 Chart 不承诺零停机。由于所有服务器池由同一个 StatefulSet 承载，同一 Helm release 下的所有服务器池共享相同的 `storageClass`、卷容量、`drivesPerNode` 和 Pod 模板。此 Chart 不支持不同硬盘规格的异构服务器池。

## 存储与数据安全

- 持久化硬盘使用名为 `data-0` 到 `data-N-1` 的 `volumeClaimTemplates`，每个 Pod 的每块硬盘对应一个 PVC。
- `persistentVolumeClaimRetentionPolicy` 在删除和缩容场景下均为 `Retain`，因此执行 `helm uninstall` 时会保留数据卷。
- `persistence.enabled: false` 使用 `emptyDir`，仅适用于可丢弃的测试部署；Pod 被移除后数据将丢失。
- 当 `drivesPerNode` 为 1 时，第 `i` 块硬盘挂载在 `persistence.mountPath`；否则挂载在 `<mountPath>/<i>`。
- 为新部署准备专用、空的硬盘，并在重启该部署时复用原有目录。同一块磁盘上的多个目录共享故障域。

## TLS

```yaml
tls:
  enabled: true
  existingSecret: openstor-tls   # 键名：public.crt 和 private.key（可选 CAs/）
```

该 Secret 以只读方式挂载到 `/etc/openstor/certs`，服务端将以 `--certs-dir /etc/openstor/certs` 启动。端点参数与健康探针会自动切换为 HTTPS。

每个 Pod 都需要对其 Pod DNS 名称有效的证书，通常是对该 release 的 Headless Service 域名签发的通配符证书。如需对外提供虚拟主机风格访问，面向客户端的证书必须覆盖存储桶主机名（通常为 `*.example.com`）；注意通配符证书不覆盖多级标签存储桶名（例如 `a.b.example.com`）。

## 访问与服务

- **客户端 Service：** 位于命名空间内的 `<release>-openstor`，类型为 `service.type`（默认 `ClusterIP`），端口为 `service.port`（默认 `9000`）。
- **Headless Service：** `<release>-openstor-headless`，设置了 `publishNotReadyAddresses: true`，以便各节点在就绪前即可互相解析。
- **健康检查端点：** `/openstor/health/live`（启动与存活探针）和 `/openstor/health/ready`（就绪探针）仅报告进程级健康状态。维护前请使用 `/openstor/health/cluster` 和 `/openstor/health/cluster/read` 检查分布式写、读法定数量。
- **Ingress 或负载均衡器：** 必须保留原始 `Host` 请求头，且不得重写路径或请求体，以确保 AWS SigV4 签名有效。请正确终结 TLS 或采用 TLS 透传。

### 域名与虚拟主机访问 {#domain-and-virtual-host-access}

设置 `server.domain`（例如 `example.com`）即可配置 `OPENSTOR_DOMAIN`。配置域名后，OpenStor 同时接受两种访问风格：

- `Host: bucket.example.com`、`GET /object` 使用虚拟主机风格：从 Host 前缀提取存储桶名，从路径提取对象名。
- Host 不匹配 `.<domain>` 的请求（例如集群 Service 名称或负载均衡器地址）继续使用路径风格 `Host/bucket/object`。

支持以逗号分隔配置多个域名，但存在重叠后缀的配置会在启动时被拒绝。虚拟主机风格访问仍需要指向 Ingress 或负载均衡器的 `*.example.com` 通配符 DNS 记录以及匹配的证书；本 Chart 不会创建 DNS 记录或 Ingress 资源。

## Values 参数参考

| 参数 | 说明 | 默认值 |
| --- | --- | --- |
| `image.repository` | 服务端镜像仓库 | `ghcr.io/openstor/openstor` |
| `image.tag` | 镜像标签；默认使用 Chart 的 `appVersion` | `""` |
| `image.pullPolicy` | 镜像拉取策略 | `IfNotPresent` |
| `imagePullSecrets` | 镜像拉取凭据 | `[]` |
| `auth.existingSecret` | **必填**，包含 `OPENSTOR_ROOT_USER` 和 `OPENSTOR_ROOT_PASSWORD` 的 Secret | `""` |
| `server.replicas` | 每个服务器池的 Pod 数 | `4` |
| `server.pools` | 服务器池数量 | `1` |
| `server.drivesPerNode` | 每个 Pod 的硬盘数 | `1` |
| `server.port` | S3 监听端口 | `9000` |
| `server.domain` | 可选的 `OPENSTOR_DOMAIN` 值 | `""` |
| `server.extraArgs` | 位于端点参数之前的额外服务端启动参数 | `[]` |
| `server.extraEnv` | 额外的容器环境变量条目 | `[]` |
| `persistence.enabled` | 使用 PVC 而非 `emptyDir` | `true` |
| `persistence.storageClass` | 硬盘 PVC 所用的 StorageClass | `""` |
| `persistence.accessModes` | PVC 访问模式 | `["ReadWriteOnce"]` |
| `persistence.size` | 每块硬盘 PVC 的容量 | `100Gi` |
| `persistence.mountPath` | 硬盘挂载基础路径 | `/data` |
| `tls.enabled` | 启用 TLS | `false` |
| `tls.existingSecret` | 包含 `public.crt` 和 `private.key` 的 Secret | `""` |
| `service.type` | 客户端 Service 类型 | `ClusterIP` |
| `service.port` | 客户端 Service 端口 | `9000` |
| `service.annotations` | 客户端 Service 注解 | `{}` |
| `podDisruptionBudget.enabled` | 是否渲染 PodDisruptionBudget | `false` |
| `podDisruptionBudget.maxUnavailable` | PDB 的 maxUnavailable 值 | `1` |
| `updateStrategy.type` | StatefulSet 更新策略 | `OnDelete` |
| `affinity` | Pod 亲和性；默认配置软主机名反亲和性 | `{}` |
| `topologySpreadConstraints` | Pod 拓扑分布约束 | `[]` |
| `nodeSelector`, `tolerations` | 调度约束 | `{}` / `[]` |
| `resources`, `securityContext`, `podSecurityContext` | 容器与 Pod 的安全上下文及资源配置 | `{}` |
| `podAnnotations`, `podLabels` | 额外的 Pod 元数据 | `{}` |
| `terminationGracePeriodSeconds` | Pod 优雅终止宽限期 | `30` |
| `clusterDomain` | 端点中使用的集群 DNS 域名 | `cluster.local` |
| `nameOverride`, `fullnameOverride` | 名称覆盖 | `""` |

## 升级与维护

`updateStrategy.type` 默认为 `OnDelete`。OpenStor 要求所有参与节点运行相同版本，并且未为分布式部署提供滚动升级规程。请将版本变更和服务器池扩容视为计划内维护操作：

1. 检查 `/openstor/health/cluster` 和 `/openstor/health/cluster/read` 以确认法定数量正常。
2. 逐个删除并重建 Pod，或逐个排空节点，确保每个纠删码集合中始终有足够数量的健康硬盘以满足写入要求。
3. 仅在确认当前拓扑与奇偶校验配置能够容忍滚动过程后，再将 `updateStrategy.type` 设为 `RollingUpdate`。

根凭据同样遵循该原则：不要在升级过程中轮换 Secret。所有节点必须继续使用硬盘中已保存的根凭据。

## 在 Kubernetes 上迁移已有 MinIO 数据

本 Helm Chart 仅部署服务端，不会运行 [OpenStor Migrator](/topics/zh-cn-migrator/)。迁移是一项全集群的离线操作，必须在 OpenStor 使用转换后的硬盘启动之前完成。

单 Pod 级别的 `initContainer` 无法执行多节点转换：迁移工具需要在同一个进程中同时访问全部 4 块源硬盘，以完成全集群预检与事务提交，而多节点部署中的每个 Pod 仅挂载其自身的硬盘。对于无法全部挂载到同一节点的本地 PersistentVolume，请将硬盘挂载到迁移主机上执行离线迁移。如果所有源 PVC 可以同时挂载到一个 Pod 中，请在安装前或将服务端副本缩容至 0 后，按照[迁移指南](/topics/zh-cn-migrator/)运行一次性 Job 完成迁移。

迁移工具会拒绝转换任何已包含 `.openstor.sys` 的硬盘，因此已经转换完成的 OpenStor 数据不会被二次转换。

## 限制

- 不提供 Operator 或 CRD；生命周期管理依赖 Helm 与人工维护。
- Chart 不包含创建存储桶、用户、策略或复制配置的 Job；请通过 S3/Admin API 或 `openstor-cli` 管理。
- 同一个 release 中的所有服务器池共享相同的硬盘规格。
- 分布式及多服务器池部署当前不支持生命周期分层转换；当前持久化 ILM 目标协议仅支持原生、单服务器池、本地纠删码存储。

+++
title = "从 MinIO 迁移"
description = "使用独立的 OpenStor Migrator 将受支持的离线 MinIO Erasure XL 部署转换为 OpenStor OSXL 1.0：支持矩阵、安全不变量、CLI 工作流与 Kubernetes 说明。"
+++

OpenStor Migrator 是位于 [openstor/migrator](https://github.com/openstor/migrator) 仓库中的独立迁移工具，采用 **GNU AGPL-3.0** 许可证。它将受支持的 MinIO 部署及其磁盘元数据转换为 OpenStor 原生的 **OSXL 1.0** 格式。它与采用 Apache-2.0 许可证的 OpenStor 服务端分属独立仓库，两者仅共享公开的 `pkg/osxl` 和 `pkg/migration` 契约。

迁移是一项**保留源数据、面向全集群的离线**操作。转换过程会在首次写入前验证完整的受支持源拓扑和元数据，对不受支持的状态明确予以拒绝，绝不会留下可静默启动的部分转换部署。

## 支持的源部署矩阵

初始支持矩阵有意保持严格收敛；任何超出该范围的情况都会被拒绝并输出阻断报告。

| 维度 | 支持值 |
| --- | --- |
| 源仓库 | 迁移工具仓库中固定提交版本对应的 `https://github.com/minio/minio` |
| 存储后端 | Erasure XL，`format.json` 中 `format: "xl"`，`xl.version: "3"` |
| 拓扑 | 4 节点，每节点 1 块硬盘，1 个服务器池，1 个纠删码集合，共 4 块硬盘 |
| 对象元数据 | XL2 头部主版本 1 次版本 3，索引元数据版本 3 |
| 可用状态 | 已干净停止、离线且只读一致；全部 4 块硬盘均在位 |
| 目标格式 | 通过目标侧拥有的 `pkg/osxl` 与 `pkg/migration` 契约生成的 OpenStor OSXL 1.0 |

超出范围且会被拒绝的场景：在线/热迁移、滚动混版运行、FS、Gateway、NAS、`xl-single`、旧版 XL2 或 JSON 元数据、外部 KMS、SSE-KMS、LDAP、etcd/CoreDNS/联邦（federation）、OPA、非 Webhook 通知、复制/ILM 远程目标，以及已分层转换（transitioned）或 free-version 对象。

受支持的源特性包括：未启用版本控制、已启用版本控制和已暂停版本控制的存储桶；null 版本、多版本与删除标记版本；内联与外部纠删码对象；已完成的分段上传对象；用户元数据、标签、对象锁定/保留/合规保留（legal-hold）元数据；受支持的压缩布局；SSE-C 与本地 SSE-S3；存储桶元数据（版本控制、对象锁定、策略、不含分层转换的生命周期、标签、配额、AES256 加密、Webhook 通知）；原生 IAM 用户、用户组、策略、映射和服务账号；以及受支持的服务端配置子系统。完整列表与所有拒绝规则请参见 [Migrator 规范](https://github.com/openstor/migrator/blob/main/docs/specs/2026-12-25-openstor-migrator-spec.md)。

## 安全不变量

1. **故障关闭（fail-closed）。** 未知的格式、版本、字段、元数据键、加密或压缩方案、拓扑状态及授权语义都会在首次写入前被拒绝。
2. **已转换防护。** 任何包含 `.openstor.sys` 的源根目录都会以 `source root ... already contains .openstor.sys` 被拒绝。已转换硬盘与未转换硬盘混用的情况同样会被拒绝。已经转换完成的 OpenStor 数据绝不会被二次转换。
3. **全集群预检。** 缺失、重复、混杂或不一致的硬盘都会导致整次运行失败。不支持仅对单块硬盘、单个存储桶或单个对象版本执行部分迁移。
4. **源数据保留。** 转换时必须通过 `--backup-dir` 指定源数据保留备份目录，并在到达持久化提交意图（commit intent）之前保持源数据逐字节不变。
5. **事务性提交。** `--state-dir` 中的持久化准备/验证/提交日志跨越全部硬盘和系统元数据根目录。暂存、恢复与回滚均需显式执行；在进入 `COMMIT_INTENT` 之后，或在任何目标进程可能已启动或修改数据之后，将拒绝执行回滚。
6. **语义等价。** 版本 ID、删除标记、内联载荷、纠删码布局、位衰减（bitrot）描述符、加密状态、策略及目标引用必须精确保留，否则转换将被拒绝。
7. **禁止静默降级。** 不受支持的本地 SSE、远程分层、转换规则或策略状态绝不会降级为明文、丢弃字段或更弱的授权语义。

## 构建

使用 `go.mod` 所要求的 Go 工具链从源码构建二进制文件：

```sh
git clone https://github.com/openstor/migrator
cd migrator
go build -o migrator .
./migrator --help
```

## 运行要求

- 全部 4 个源硬盘根目录必须是同一迁移进程可见的本地目录。该工具不会一次仅迁移一块硬盘。
- 源部署必须已停止且处于静默状态，且 4 块硬盘全部在位。
- 执行 `convert` 时必须提供 `--state-dir` 和 `--backup-dir`。两者都必须是位于所有源根目录之外的专用目录。`convert` 要求启动时状态目录与备份目录均为空；如果目录不存在则会以 `0700` 权限创建，且会拒绝位于源根目录内部的路径。请为备份目录预留足以容纳源部署完整保留副本的空间。
- 可选的本地 SSE-S3 主密钥，以及源根凭据和目标根凭据。凭据值采用 `ACCESS_KEY:SECRET_KEY` 格式。
- 密钥文件必须是常规的非符号链接文件，且不得对同组或其他用户开放权限（模式 `0600`）。也可使用以下环境变量替代：
  - `OPENSTOR_MIGRATOR_MASTER_KEY`
  - `OPENSTOR_MIGRATOR_SOURCE_CREDENTIALS`
  - `OPENSTOR_MIGRATOR_TARGET_ROOT_CREDENTIALS`

在 Kubernetes 环境中，环境变量是更实用的选择：kubelet 会以符号链接方式挂载 Secret 卷，而迁移工具的密钥文件校验会拒绝符号链接。

## 迁移流程

转换前先停止所有 MinIO 节点，然后在迁移主机上执行以下步骤。

1. **预检（Preflight）：**

```sh
./migrator check \
  --source-root /mnt/src/disk1 \
  --source-root /mnt/src/disk2 \
  --source-root /mnt/src/disk3 \
  --source-root /mnt/src/disk4 \
  --master-key-file /secure/master.key \
  --source-credentials-file /secure/source.creds \
  --target-root-credentials-file /secure/target.creds
```

`check` 会输出 `OK deployment=... drives=4 objects=... system_documents=...`，或以非零退出码返回 `BLOCKED: <reason>`。此命令不会执行任何写入。

2. **转换（Convert）：**

```sh
./migrator convert \
  --source-root /mnt/src/disk1 \
  --source-root /mnt/src/disk2 \
  --source-root /mnt/src/disk3 \
  --source-root /mnt/src/disk4 \
  --state-dir /secure/migrator-state \
  --backup-dir /secure/migrator-backup \
  --master-key-file /secure/master.key \
  --source-credentials-file /secure/source.creds \
  --target-root-credentials-file /secure/target.creds
```

成功后会输出 `COMMITTED txn=... deployment=... objects=... system_documents=...`。

3. **校验（Verify）：**

```sh
./migrator verify --state-dir /secure/migrator-state
```

4. **启动 OpenStor：** 使用相同的 4 个端点、拓扑与根凭据启动 OpenStor，随后通过 `openstor-cli` 或 [OpenStor SDK](/topics/zh-cn-cli-sdk/) 回读并验证存储桶、对象、版本、IAM 及系统配置。

### 中断或失败的转换处理

检查日志状态并显式执行恢复或回滚：

```sh
./migrator recover --state-dir /secure/migrator-state
./migrator recover --state-dir /secure/migrator-state --commit
./migrator rollback --state-dir /secure/migrator-state
```

- `recover` 用于报告日志状态；`recover --commit` 用于将已完全暂存的事务向前提交。
- `rollback` 使用源数据保留备份撤销未提交的事务。进入 `COMMIT_INTENT` 后将拒绝回滚。
- 切勿在部分转换的部署上启动 OpenStor。请先修复或恢复迁移状态。

### 退出码

| 退出码 | 含义 |
| --- | --- |
| `0` | 命令执行成功 |
| `1` | 用法或参数标志错误 |
| `2` | 预检被阻断或转换失败 |
| `3` | 完整性校验违例，或回滚被拒绝 |
| `4` | 校验、恢复或回滚错误 |

## 在 Kubernetes 上运行

[OpenStor Helm Chart](/topics/zh-cn-charts/) 不包含迁移工具，且单 Pod 的 `initContainer` 无法执行多节点迁移：迁移工具需要将全部 4 块源硬盘挂载到同一个进程中，而多节点部署中的 StatefulSet Pod 仅挂载自身的硬盘。

支持的两种方式：

- **离线迁移（推荐）：** 将 4 块源硬盘挂载到迁移主机上运行迁移工具，然后使用 [Helm Chart](/topics/zh-cn-charts/) 在这些硬盘上部署 OpenStor。
- **一次性 Kubernetes Job：** 仅当全部 4 个源 PersistentVolumeClaim 能够同时挂载到同一个 Pod 中时适用（例如共享 RWX 存储，或可同时挂载到单节点的本地卷）。在安装前或将服务端副本缩容至 0 后，将 4 个源 PVC 以及 state 和 backup PVC 挂载到 Job 中，并通过环境变量传递密钥：

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: openstor-migrator
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrator
          image: ghcr.io/openstor/migrator:<reviewed-tag> # 镜像发布后可用；否则请从源码构建
          env:
            - name: OPENSTOR_MIGRATOR_SOURCE_CREDENTIALS
              valueFrom:
                secretKeyRef: { name: openstor-migration, key: source-credentials }
            - name: OPENSTOR_MIGRATOR_TARGET_ROOT_CREDENTIALS
              valueFrom:
                secretKeyRef: { name: openstor-migration, key: target-root-credentials }
            - name: OPENSTOR_MIGRATOR_MASTER_KEY
              valueFrom:
                secretKeyRef: { name: openstor-migration, key: master-key, optional: true }
          args:
            - convert
            - --source-root=/drives/disk1
            - --source-root=/drives/disk2
            - --source-root=/drives/disk3
            - --source-root=/drives/disk4
            - --state-dir=/migration/state
            - --backup-dir=/migration/backup
          volumeMounts:
            - { name: disk1, mountPath: /drives/disk1 }
            - { name: disk2, mountPath: /drives/disk2 }
            - { name: disk3, mountPath: /drives/disk3 }
            - { name: disk4, mountPath: /drives/disk4 }
            - { name: state, mountPath: /migration/state }
            - { name: backup, mountPath: /migration/backup }
      volumes:
        - name: disk1
          persistentVolumeClaim: { claimName: data-0-openstor-0 }
        - name: disk2
          persistentVolumeClaim: { claimName: data-0-openstor-1 }
        - name: disk3
          persistentVolumeClaim: { claimName: data-0-openstor-2 }
        - name: disk4
          persistentVolumeClaim: { claimName: data-0-openstor-3 }
        - name: state
          persistentVolumeClaim: { claimName: openstor-migrator-state }
        - name: backup
          persistentVolumeClaim: { claimName: openstor-migrator-backup }
```

Chart 创建的 PVC 遵循 `<volumeClaimTemplate>-<statefulset>-<ordinal>` 命名规则（例如服务器池 1 的首个 Pod 对应 `data-0-openstor-4`），运行 Job 前请先确认实际名称。`state` 与 `backup` 必须是位于源硬盘之外的专用空 PVC；切勿将 `emptyDir` 用作备份存储。转换成功后，请在启动或扩容服务端之前先运行 `verify`，并保留备份 PVC 直至部署验收通过。

## 相关文档

- [Kubernetes 与 Helm 概述](/topics/zh-cn-kubernetes/)
- [Helm Chart](/topics/zh-cn-charts/)
- [Migrator 状态与验证记录](https://github.com/openstor/migrator/blob/main/docs/status.md)
- [Migrator 规范](https://github.com/openstor/migrator/blob/main/docs/specs/2026-12-25-openstor-migrator-spec.md)

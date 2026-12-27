+++
title = "从 MinIO 迁移"
description = "使用独立的 OpenStor Migrator 将受支持的离线 MinIO Erasure XL 部署转换为 OpenStor OSXL 1.0：支持矩阵、安全不变量、CLI 工作流与 Kubernetes 说明。"
+++

OpenStor Migrator 是位于 [openstor/migrator](https://github.com/openstor/migrator) 仓库中的独立迁移工具，采用 **GNU AGPL-3.0** 许可证。它将受支持的 MinIO 部署及其磁盘元数据转换为 OpenStor 原生的 **OSXL 1.0** 格式。它与采用 Apache-2.0 许可证的 OpenStor 服务端分属独立仓库；其生产/根模块只共享公开的 Apache-2.0 `pkg/osxl`、`pkg/migration`、`pkg/s3/checksum` 与 `pkg/bucket/object/lock` 包。嵌套的测试驱动模块带有仅用于测试的 MinIO/来源依赖，`Dockerfile.test` 只为端到端测试构建固定版本的 MinIO 源码；两者都不是迁移工具二进制的生产运行时依赖。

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
| 目标格式 | 通过目标侧拥有的 `pkg/osxl` 与 `pkg/migration` 契约生成的 OpenStor OSXL 1.0，并由 `pkg/s3/checksum` 与 `pkg/bucket/object/lock` 校验目标元数据 |

超出范围且会被拒绝的场景：在线/热迁移、滚动混版运行、FS、Gateway、NAS、`xl-single`、旧版 XL2 或 JSON 元数据、外部 KMS、SSE-KMS、LDAP、etcd/CoreDNS/联邦（federation）、OPA、非 Webhook 通知、复制/ILM 远程目标，以及已分层转换（transitioned）或 free-version 对象。

受支持的源特性包括：未启用版本控制、已启用版本控制和已暂停版本控制的存储桶；null 版本、多版本与删除标记版本；内联与外部纠删码对象；已完成的分段上传对象；用户元数据、标签、对象锁定/保留/合规保留（legal-hold）元数据；受支持的压缩布局；SSE-C 与本地 SSE-S3；存储桶元数据（版本控制、对象锁定、策略、不含分层转换的生命周期、标签、配额、AES256 加密、Webhook 通知）；原生 IAM 用户、用户组、策略、映射和服务账号；以及受支持的服务端配置子系统。完整列表与所有拒绝规则请参见 [Migrator 规范](https://github.com/openstor/migrator/blob/main/docs/specs/2026-12-25-openstor-migrator-spec.md)。

## 现代 S3 元数据转换行为

迁移工具使用公开 Apache-2.0 的 OpenStor 目标编解码包（`pkg/s3/checksum` 与
`pkg/bucket/object/lock`）校验现代对象状态元数据，只有在完整状态有效且内部一致时
才逐字节保留。`migration.TargetFormatVersion` 保持为 `1`；不引入 OSXL 版本变更或
新存储格式。

### 接受的版本化源状态键

以下精确 MinIO 命名空间键（键名不区分大小写，目标使用规范拼写）只有通过校验后才
映射并保留：

| 源 MinIO 键 | 目标 OpenStor 键 | 保留前必须通过的校验 |
| --- | --- | --- |
| `x-minio-internal-s3-checksum-v1` | `X-OpenStor-Internal-S3-Checksum-V1` | 严格 V1 校验和元数据；受支持的算法/类型矩阵；合法 base64 摘要；COMPOSITE 带正整数分片数且 CRC64NVME 不得使用 COMPOSITE |
| `x-minio-internal-s3-part-checksums-v1` | `X-OpenStor-Internal-S3-Part-Checksums-V1` | 严格 V1 分片状态；非空且从 1 开始连续的分片；合法大小/摘要；必须伴随校验和元数据；分片大小合计等于目标逻辑对象大小；完成计算结果与校验和元数据一致；状态必须匹配转换后的物理分片布局：无标记状态匹配物理分片号与逐片逻辑大小，带标记的合并状态（marker-compacted）完全匹配多分片物理布局，或在仅有一个物理分片时必须是第 1 片覆盖整个逻辑对象大小 |
| `x-minio-internal-s3-upload-identity-v1` | `X-OpenStor-Internal-S3-Upload-Identity-V1` | 严格 V1 上传身份；`completed` 为 true；桶名/对象名与转换对象一致；版本/null 状态与转换对象版本一致；零版本对象在未启用版本控制的桶中必须使用空形式，在启用或暂停版本控制的桶中必须使用字面 `null` 形式 |
| `x-minio-internal-s3-logical-parts-v1` | `X-OpenStor-Internal-S3-Logical-Parts-V1` | 规范 base64 SHA-256 标记等于原始分片状态值的逻辑分片标记；要求存在分片状态；多分片状态要求匹配的已完成上传身份 |
| `x-minio-internal-s3-event-hold-v1` | `X-OpenStor-Internal-s3-event-hold-v1` | 严格 event-hold 状态 JSON；合法 `GOVERNANCE`/`COMPLIANCE` 模式、`ON`/`OFF` 状态与有界单一时长单位；`ON` 要求时长；`OFF` 要求非零高水位与释放时间；转换后的存储桶必须依据其对象锁定配置启用 Object Lock |

删除标记不能携带以上任何状态键。部分、冲突、未知字段、错误版本、身份不匹配、
标记哈希错误、算法/类型/摘要非法、分片状态与物理分片布局不匹配、标记形状不匹配、
零版本身份与版本控制状态不匹配，或未启用 Object Lock 的桶上的 event-hold 状态
都会在首次写入前被拒绝，绝不会通过丢弃字段来使转换成功。

逻辑对象大小遵循目标 `crypto.GetActualSize` 规则：压缩对象使用内部 `actual-size`，
未压缩的加密对象使用解密后大小，旧版明文对象在缺少实际大小时回退到分片大小。
分片状态合计与逐片大小必须与该布局一致，畸形压缩或加密布局在首次写入前被拒绝。

### 明确拒绝的源元数据

- **MinIO 内部 `crc` 绝不是 S3 逻辑校验和。** 键 `x-minio-internal-crc` 属于
  不透明/bitrot 相关元数据；迁移工具明确拒绝它，绝不映射为
  `X-OpenStor-Internal-S3-Checksum-V1` 或其他逻辑校验和键，也不会静默丢弃。
  包含该键的源对象会以退出码 `2` 阻断转换。
- **活动分片状态继续被阻断。** `.minio.sys/multipart` 状态被拒绝；用户元数据中的
  `x-minio-multipart-checksum` / `x-minio-multipart-checksum-type` 作为活动分片
  校验和标记被拒绝。
- **未知或保留键 fail closed。** 未知 `x-minio-internal-*` 键、transition/tier/
  free-version 状态、源中已使用 `X-OpenStor-Internal-` / `x-openstor-internal-`
  的键、SSE-KMS 元数据与非法 event-hold 形式都在首次写入前拒绝。
- **目标契约固定版本：**迁移工具模块固定
  `github.com/openstor/openstor v0.0.0-20261227040235-d435b92230d6`（提交
  `d435b92230d6`），使用公开 `pkg/osxl`、`pkg/migration`、`pkg/s3/checksum`
  与 `pkg/bucket/object/lock` 校验包。该目标提交当前尚未公开发布，可能无法从公开
  Go 模块代理解析；在发布之前，解析或构建时需要访问固定版本的 OpenStor
  源码/工作区缓存。不导入任何 OpenStor `internal/` 包，也不把 AGPL 代码移入
  Apache-2.0 仓库。

### 验证边界与未验证的真实源场景

固定的真实 MinIO 源不会发出上述精确版本化 `s3-*-v1` 源键，因此接受的映射仅通过
合成转换夹具、目标公开编解码器往返及单元/竞态测试验证；历史四节点真实源 E2E 是在
较早的 OpenStor `5de4f9c738e9aeebd5cf670776e6bcaf2d8a855c` 目标上、现代状态映射
出现之前通过的。**未验证：**携带 `x-minio-internal-crc`（预期拒绝）或精确版本化
校验和/上传身份/逻辑分片/event-hold 键的真实 MinIO 源 E2E，以及迁移这些状态后对
OpenStor `d435b92230d6` 目标的真实回读。这些真实源场景仍未验证，需要新的 E2E 运行；
不得把单元或往返证据报告为真实源验证。当前证据见
[迁移工具状态](https://github.com/openstor/migrator/blob/main/docs/zh_CN/status.md)。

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

多架构容器镜像（`linux/amd64`、`linux/arm64`）发布到 `ghcr.io/openstor/migrator`，并在配置 Docker Hub 凭据时同时发布到 `openstor/migrator`。Canary 构建使用 `:canary` 与 `:sha-<short>`；发布镜像使用不可变的 `RELEASE.YYYY-MM-DDTHH-MM-SSZ` 标签，`latest` 仅在发布后通过摘要单独提升。迁移工作请使用经过审核的发布标签，而不是 `:canary`：

```sh
docker run --rm ghcr.io/openstor/migrator:<reviewed-tag> --version
```

将四个离线源硬盘根目录以及状态与备份目录挂载到容器中，并通过环境变量提供密钥值。在作出任何生产使用声明前，仍须满足 [migrator 状态](https://github.com/openstor/migrator/blob/main/docs/zh_CN/status.md) 中的发布门槛。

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
          image: ghcr.io/openstor/migrator:<reviewed-tag> # 使用经过审核的发布标签，不要使用 :canary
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

+++
title = "S3 API 兼容性"
description = "OpenStor S3 兼容性：校验和算法与类型、流式完整性、精确对象与分片上限、条件操作、GetPart、分片 VersionId、Object Lock event hold、复制行为与被排除的 AWS 接口。"
+++

OpenStor 实现了带明确能力响应头且故障关闭的 S3 兼容 API。S3 兼容并不意味着
AWS S3 的所有功能都已实现。本页说明服务端现代 S3 协议行为；存储与拓扑限制见
[服务限制](/topics/zh-cn-openstor-limits/)，客户端说明见
[CLI 与 SDK](/topics/zh-cn-cli-sdk/)；内嵌 [OpenStor Console](/topics/zh-cn-dashboard/)
使用短期 STS 凭据与 SigV4 直接访问 S3/STS，并采用精确源 CORS 与相同的 HTTPS/环回规则。

## 对象与请求上限

| 条目 | OpenStor 行为 |
| --- | --- |
| 分片逻辑对象上限 | **50 TB** = `50,000,000,000,000` 字节（45.474735 TiB） |
| 单次 `PutObject` / POST 请求上限 | **5 TiB** |
| 直接 `CopyObject` 源对象上限 | **5 TiB** 逻辑明文大小 |
| 分片大小 | 5 MiB–**5 GiB**；最后一片可以更小，包括 0 B |
| `UploadPartCopy` | 受 **5 GiB** 分片上限约束 |
| 每次分片上传的分片数 | 最多 **10,000** 片 |
| 10,000 × 5 GiB 理论分片布局 | `53,687,091,200,000` 字节 = 53.6870912 TB = 48.828125 TiB |

50 TB 逻辑对象上限独立于保留的 5 TiB 单次 PUT 与直接 CopyObject 上限。
CompleteMultipartUpload 与配额统计使用逻辑明文大小，而不是压缩/加密后的物理
大小。因此 50 TB 对象必须使用分片上传，不能通过单个 HTTP 请求完成；稀疏或
算术边界测试不代表已经执行物理 50 TB 传输。

这些是服务端限制。内嵌 [OpenStor Console](/topics/zh-cn-dashboard/) 是纯静态前端，
通过浏览器 S3 SDK 以短期 STS 凭据和 SigV4 直接访问 S3/STS，没有独立的后端上传限制配置。
浏览器传输与 ZIP 下载仍受这些服务端限制、浏览器内存/预览限制、代理以及会话有效期约束。
超过浏览器实际限制的传输请使用支持分片上传的 S3 客户端。

## 校验和与流式完整性

OpenStor 支持十种校验和算法。值均为原始摘要的 base64 编码，不是十六进制。

| 算法 | 单次 PUT / UploadPart | 分片 `FULL_OBJECT` | 分片 `COMPOSITE` |
| --- | --- | --- | --- |
| `CRC32` | 支持 | 支持 | 支持 |
| `CRC32C` | 支持 | 支持 | 支持 |
| `CRC64NVME` | 支持 | 支持 | **不支持** |
| `SHA1` | 支持 | 不支持 | 支持 |
| `SHA256` | 支持 | 不支持 | 支持 |
| `SHA512` | 支持 | 不支持 | 支持 |
| `MD5` | 支持 | 不支持 | 支持 |
| `XXHASH3` | 支持 | 不支持 | 支持 |
| `XXHASH64` | 支持 | 不支持 | 支持 |
| `XXHASH128` | 支持 | 不支持 | 支持 |

- **默认校验和：** 未显式选择额外校验和的新上传（包括仅携带 `Content-MD5`
  的请求）采用默认 **CRC64NVME / FULL_OBJECT**。没有已存校验和状态的旧对象
  仍然有效，不会凭空生成校验和。
- **Content-MD5：** 仅验证请求体完整性，不会持久化为
  `x-amz-checksum-md5` 状态，也不会抑制所选/默认对象校验和。显式选择
  `x-amz-checksum-md5` 或 `x-amz-checksum-algorithm: MD5` 才会持久化 MD5 状态。
- **分片校验和：** 初始化时固定算法与 `COMPOSITE`/`FULL_OBJECT` 类型。
  `COMPOSITE` 对原始分片摘要拼接后哈希并附加 `-N`；`FULL_OBJECT` 对
  `CRC32`、`CRC32C`、`CRC64NVME` 使用 CRC 线性合并。每个完成分片必须恰有一个
  所选算法摘要，完成分片号必须连续。
- **流式上传：** 支持签名与匿名无签名 trailer 形式
  `STREAMING-UNSIGNED-PAYLOAD-TRAILER` 与
  `STREAMING-AWS4-HMAC-SHA256-PAYLOAD-TRAILER`。校验和针对解码后的对象字节，
  而不是 `aws-chunked` 框架字节；最终零块与 trailer 在提交元数据或重命名前
  被完整读取并验证。畸形分块、重复/冲突选择、非法 base64、截断、尾随垃圾或
  在完成前取消都不会提交数据。
- **XML 请求完整性：** 仅 `DeleteObjects`、`PutObjectRetention`、
  `PutObjectLegalHold` 与 `PutBucketLifecycle` 四个端点接受 `Content-MD5`
  或受支持的校验和头作为请求体完整性，并在变更前拒绝缺失或不匹配的完整性。
  其他 XML 配置端点未被扩展，不会因缺失 Content-MD5 或校验和头而拒绝请求，
  包括 `PutBucketVersioning`、对象锁定配置、策略、标签、通知、加密、复制、
  `PutObjectTagging`、ACL、`RestoreObject` 与 `CompleteMultipartUpload`。
- **读取与列表：** `GetObject`/`HeadObject` 在合适的完整响应中支持
  `x-amz-checksum-mode: ENABLED`。对象/版本列表只返回 `ChecksumAlgorithm` 与
  `ChecksumType`，不会返回逐对象摘要值。`GetObjectAttributes` 支持
  `ETag`、`Checksum`、`ObjectParts`、`StorageClass` 与 `ObjectSize`；
  `x-amz-max-parts` 默认 1000 且上限为 1000，`x-amz-part-number-marker` 接受
  0–10,000。其 XML 返回 `<ETag>`，不设置 HTTP `ETag` 响应头。
- **关闭校验和仅用于诊断：** 关闭客户端校验和计算（`WHEN_REQUIRED`/无校验和
  模式）绝不是 OpenStor 的必需配置，仅可用于隔离故障客户端或代理进行诊断。
  正常使用应保留当前 AWS SDK 默认校验和行为。

## 操作支持与限制

### 分片 VersionId

启用版本控制时，分片初始化会冻结所选版本 ID、null 版本状态与不可变初始化
时间。OpenStor 在 `CreateMultipartUpload`、`UploadPart`、`UploadPartCopy`、
`ListParts`、`AbortMultipartUpload` 以及 `ListMultipartUploads` 每个上传条目中
返回同一 VersionId。当前版本排序依据初始化时间而非完成时间。在暂停版本控制的
桶中，较旧的 null 上传若在新 null 上传完成后才完成，会被拒绝并返回
`ConditionalRequestConflict`（`409`），不会改写较新的对象或元数据。原 SDK
字符串返回签名保持兼容，新增结果 API 暴露 VersionId。

### GetPart 与已完成分片状态

`GetPart` 使用 `GET /{bucket}/{object}?part&partNumber=N&uploadId=ID`，流式
读取单个分片，不会缓冲 5 GiB 分片。

- 支持进行中与已完成上传，并返回
  `x-amz-multipart-upload-status: IN_PROGRESS | COMPLETED`、ETag、存储类型、
  所选 VersionId 以及请求的分片校验和。
- 已完成读取通过持久化上传身份解析到该上传创建的精确版本（包括历史版本）。
  已清除版本或未知上传明确失败；缺少身份映射的旧上传不会被猜测接受。
- 必须携带 `part` 标记；只带 `?partNumber=N` 仍是普通对象读取。范围限制在
  所选分片内。
- 进行中读取除相应对象版本权限外还要求 `s3:GetIncompleteUpload`。非连续已完成
  分片会被拒绝；SSE-C 不支持 GetPart，SSE-S3 支持。
- 文件系统后端无法读取被覆盖的历史已完成版本；单池/分布式 XL 可以读取已存在
  历史版本。多池选择上传原有池，不会在无关池中创建新上传。
- 已归档/分层转换（transitioned）的已完成对象返回明确状态错误，而非部分数据。

### 条件操作

能力响应头用于声明服务端支持，使用前请检查运行中的服务端版本。

| 操作 | 条件 | 能力/行为 |
| --- | --- | --- |
| `PutObject`、`CompleteMultipartUpload` | `If-None-Match: *` | `X-OpenStor-Conditional-Writes: v1`；仅不存在时创建 |
| `PutObject`、`CompleteMultipartUpload` | `If-Match: "<etag>"`、`If-Match: *` | `X-OpenStor-Conditional-Match: v1`；文件系统或本地单池纠删码；强 ETag 或 `*` |
| `CopyObject` | 目标 `If-None-Match: *` | `X-OpenStor-Conditional-Copy: v1`；文件系统或本地单池纠删码 |
| `DeleteObject` | 强 `If-Match: "<etag>"` | `X-OpenStor-Conditional-Delete: v1`；文件系统或本地单池纠删码 |
| `DeleteObjects` | 逐项 XML `<ETag>` | 强 ETag 需 `s3:GetObject` + `s3:DeleteObject`；`*` 仅需删除权限 |

- 条件写入与分片完成在提交锁内重新检查目标；`If-Match` 要求 SigV4 且条件头
  在 `SignedHeaders` 中，并要求 `s3:PutObject` 与 `s3:GetObject`。弱标签、
  标签列表、组合条件头、不支持的存储配置、压缩当前对象、目录与占位校验器都会
  明确失败。
- 目标条件必须放在 `CompleteMultipartUpload` 上，而非初始化或单个分片。失败
  不会消费上传。初始化/分片/中止、批量删除、元数据修改、浏览器 POST、Snowball
  解包上的目标条件会被拒绝；复制源 `x-amz-copy-source-if-match` 仍是独立条件。
- 条件 `CopyObject` 不提供两键原子重命名；拒绝目标 `If-Match`、非通配符或
  多个 `If-None-Match`、显式目标版本及复制/导入头。
- **条件删除结果：** ETag 不匹配或**当前删除标记**（`DeleteMarker`）在条件删除
  路径返回 `412 PreconditionFailed`；有权限的缺失当前对象返回 `404 NoSuchKey`。
  两者都不会删除对象。无条件 DELETE 对缺失对象仍返回 `204`。条件写入保持独立
  契约：当前删除标记对写入 `If-Match` 视作缺失（`404`），而非 `412`。
- 条件 `DeleteObjects` 支持逐项 `<ETag>`/`*`，在删除锁内评估，按原始请求索引
  返回结果（重复条目镜像同一结果），冲突的重复条件整请求 `400` 拒绝，
  `ETag` 加 `VersionId` 在变更前拒绝。版本化桶上的条件删除沿用当前键删除并
  创建删除标记，不会清除历史版本。
- 条件删除仅支持文件系统与本地单池纠删码，排除缓存、分布式/多池、网关、联邦、
  配置复制规则的桶、显式版本（含 `null`）及强制删除/绕过保留头。生命周期、
  保留策略与 legal hold 仍然生效。

策略条件键 `s3:if-match`/`s3:if-none-match` 绑定真实请求值；
`s3:GetObjectAttributes`/`s3:GetObjectVersionAttributes` 与
`s3:GetIncompleteUpload` 为新操作提供 IAM 支持。详见
[IAM 与桶策略](/topics/zh-cn-multi-user/)。

### ListDirectoryBuckets 适配

`ListDirectoryBuckets` 返回空的 `ListAllMyDirectoryBucketsResult`（`<Buckets/>`），
校验 `max-directory-buckets`（0–1000）与 continuation token 长度（0–1024）。
即使到达末尾空页，客户端提供的非空 token 也会原样回显；客户端必须在 token
重复时停止。它使用普通 SigV4 S3 凭据作为兼容适配，并非 S3 Express 会话凭据。
裸 `continuation-token` 仍走普通 `ListBuckets` 分页。

## Object Lock event hold

Event hold 在固定 `GOVERNANCE`/`COMPLIANCE` 保留与 legal hold 之外提供动态事件
保留。桶 `<DefaultRetention>` 支持仅 event hold 默认值（`Mode` 加
`<DefaultEventHold>`）、固定默认值或二者组合；对象 `<Retention>` 支持
`EventHold` 与 `EventHoldDuration`。请求头为
`x-amz-object-lock-event-hold: ON|OFF`、
`x-amz-object-lock-event-hold-duration-days` 与
`x-amz-object-lock-event-hold-duration-years`。

- `ON` 要求保留模式与恰好一个正时长：1–36,500 天或 1–100 年；显式
  retain-until 日期不得早于计算出的下限。
- `OFF` 不接受新时长，用于释放活跃 ON 保留或设置显式固定日期。任何 Object Lock
  请求头都会抑制整个桶默认值的继承。
- 权威状态以 JSON 持久化到 `X-OpenStor-Internal-s3-event-hold-v1`，包含模式、
  ON/OFF 状态、时长、可选显式最小日期、释放时间与高水位保留日期。读取无副
  作用；ON 生效日期为 `max(显式最小日期, 之前高水位, now + 时长)`，OFF 最终
  日期为 `max(显式最小日期, 之前高水位, 释放时间 + 已存时长)`。缩短时长不会
  让高水位倒退。
- 删除与覆盖路径（含批量删除与生命周期过期）强制执行 event hold 与 legal hold。
  Governance 可经授权绕过，Compliance 不可绕过。
- 策略键 `s3:object-lock-event-hold`（`ON|OFF`）与
  `s3:object-lock-event-hold-duration-days` 评估请求值；1 年按 365 天换算。
  详见[对象锁定与保留](/topics/zh-cn-bucket-retention/)。
- 复制通过认证复制字段传递 event hold，且要求目标启用 Object Lock。源端释放
  通过专用保留更新复制，目标依据目标时间、已存时长与已有下限重新计算最终日期，
  不复制过期源时间戳。

## 复制行为

- 高级复制请求使用 `X-OpenStor-Source-*` 与 `x-openstor-force-delete`，不接受
  旧 `X-Minio-*` 请求头。服务端内部 `X-OpenStor-Internal-*` 元数据不会作为
  HTTP 请求头发送。
- 校验和算法/类型、event hold、源 VersionId 与原始上传身份仅通过有界认证复制
  字段传输；普通客户端无法设置，认证目标请求需要 `s3:ReplicateObject`。
- 分片校验和状态使用目标分片 API 按原始逻辑分片边界、目标计算并验证的分片摘要
  以及标准完成 XML 复制；超过 5 TiB 的大分片对象即使没有旧校验和状态也走该
  有界路径，不通过请求头发送分片映射。
- 目标完成前验证内容、校验和、分片/上传身份指纹、ETag、VersionId、MTime、
  逻辑大小、元数据与 event-hold 状态；失败保持 `PENDING`/`FAILED`，重试与取消
  会中止陈旧的目标上传。
- **不支持 SSE-C 后台复制**（服务端不持有客户密钥）；支持 SSE-S3/本地加密。
  详见[存储桶复制](/topics/zh-cn-bucket-replication/)。

## CLI、SDK 与 Console 指南

- 默认 OpenStor CLI 客户端保持 `TrailingHeaders` 关闭；显式校验和选项需要单独
  构造启用校验和的 SDK 客户端。这是客户端策略，并非要求服务端关闭校验和。
- **可用性说明：** 本页的现代 API 与限制存在于经审查的功能提交中，由应用以 Go
  提交伪版本固定。`openstor-sdk/v8` 与 `openstor-kits` 是没有独立发布标签或构建
  产物的内部库；使用前请核对实际使用的应用发布所固定的伪版本及其 `go.sum` 条目。
  Go 模块代理只能提供已推送的提交。
- 在经审查的 OpenStor SDK v8 功能提交中，SDK 提供校验和、`GetPart`、分片
  VersionId（含新增初始化/中止结果 API）、event-hold 模型、条件复制/完成、以及
  批量删除逐项 ETag 选项。SDK 对象级上限为 50 TB，未知大小内存估算默认 5 TiB；
  可显式配置 `UploadLimits`。32 位客户端在 `GetObjectAttributes` 数值超出平台
  `int` 范围时返回明确错误；服务端发布仅面向 64 位平台。
- CLI `cp`、`mirror` 与 `retention set` 支持 `--event-hold` 与
  `--event-hold-duration`；`retention info`/`stat` 显示有效 event-hold 状态。
  CLI 为 event hold、条件删除和校验和失败返回用户可读错误；内嵌 Console 直接
  展示服务端 S3/Admin 错误响应。
- 内嵌 Console 保留标准 S3 Object Lock（保留与法律保留）与生命周期设置。它不提供
  event hold、复制或 ILM 管理页面；OpenStor event hold、复制与 ILM 请使用 CLI、
  S3 或 Admin API 管理。

## 被排除或未实现的 AWS 接口

以下能力被明确排除或尚未实现，必须显式失败而不能回落到其他 S3 操作：

- **KMS 与外部加密：** SSE-KMS、DSSE-KMS、外部 KMS、`UpdateObjectEncryption`、
  KMS 特定校验和/复制语义与 KMS 加密上下文。本地 SSE-S3 与 SSE-C 在文档范围内
  受支持。
- **S3 Express / 目录桶：** 真实 S3 Express One Zone 端点、`CreateSession`
  （`GET` 与 `POST ?session` 返回 `501`）、会话凭据与
  `s3express:ListAllMyDirectoryBuckets`。`ListDirectoryBuckets` 仅是上文的空
  兼容适配。
- **注解与元数据接口：** S3 对象注解（不重新引入 SDK `AnnotationDirective`）、
  S3 Metadata/Tables/Vectors、access points、Object Lambda、
  `WriteGetObjectResponse` 与 `?rename`（返回 501；非原子重命名请使用复制加
  条件删除）。
- **其他接口：** S3 Select（`<Type>SELECT</Type>` 恢复返回 501；普通 `<Days>`
  RestoreObject 保留）、Inventory、Storage Lens、ABAC、public-access-block/
  ownership controls、桶默认存储类 API、ObjectTorrent，以及不支持的桶配置
  操作（ACL 为兼容占位；逐桶 CORS 未实现；见[服务限制](/topics/zh-cn-openstor-limits/)）。
- **不支持的条件/变更形式：** 初始化、分片、中止、元数据修改、浏览器 POST、
  Snowball 解包上的条件，以及未声明的多池/分布式拓扑；通配符/弱/列表校验器与
  不支持的显式版本/导入组合按文档返回 `400`/`501`。

延伸阅读：[服务限制](/topics/zh-cn-openstor-limits/)、
[版本控制](/topics/zh-cn-bucket-versioning/)、
[对象锁定与保留](/topics/zh-cn-bucket-retention/)、
[存储桶复制](/topics/zh-cn-bucket-replication/)、
[CLI 与 SDK](/topics/zh-cn-cli-sdk/)。

实现契约的源码（固定提交）：
[校验和编解码器与矩阵](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/pkg/s3/checksum/algorithm.go)、
[校验和元数据](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/pkg/s3/checksum/metadata.go)、
[对象/分片限制](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/internal/storage/types/constants.go)、
[条件匹配/删除](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/internal/s3api/object-conditional-match.go)、
[event hold 状态](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/pkg/bucket/object/lock/event_hold.go)
与 [GetPart](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/internal/s3api/object-part-handler.go)。

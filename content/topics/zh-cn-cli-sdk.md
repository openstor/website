+++
title = "CLI 与 SDK"
description = "使用 openstor-cli、内嵌 OpenStor Console、OpenStor Go SDK 或任意 S3 兼容客户端连接 OpenStor。"
+++

OpenStor 是 S3 兼容的对象存储服务端，因此任何支持 AWS SigV4 的 S3 客户端都可以与其连接。该项目同时维护纯命令行工具（CLI）、服务端内嵌浏览器 Console 以及 Go SDK。

## OpenStor CLI

[openstor-cli](https://github.com/openstor/openstor-cli) 是一个基于 Apache-2.0 许可证的命令行工具，涵盖存储桶、对象、版本控制、生命周期、IAM、复制与通知。CLI 发行版仅包含 `openstor-cli`；Console 是服务端内嵌静态前端，不属于 CLI 发行产物或本地别名模式。

```sh
openstor-cli alias set local http://127.0.0.1:9000 openstor "$OPENSTOR_ROOT_PASSWORD"
openstor-cli ls local/
openstor-cli mb local/backups
openstor-cli cp ./data local/backups/
```

终端客户端配置见 [OpenStor CLI README](https://github.com/openstor/openstor-cli/blob/main/README.md)。

### 端点 TLS 与 CA 配置 {#cli-endpoint-ca}

OpenStor CLI 始终是纯命令行客户端，不添加 Console 页面、浏览器/OIDC 登录、前端资源、Console API、Console 专用命令或 Console 发布行为，也绝不读取 Console 配置。

S3/STS 端点与独立 Admin/管理端点具有对称且彼此独立的 CA 覆盖配置：

| 端点 | 命令行参数 | 别名 JSON 键 | 全局环境变量 | 别名环境变量 |
| --- | --- | --- | --- | --- |
| S3/STS | `--ca` | `caFile` | `OPENSTOR_CLI_CA` | `OPENSTOR_CLI_CA_<alias>` |
| Admin | `--admin-ca` | `adminCAFile` | `OPENSTOR_CLI_ADMIN_CA` | `OPENSTOR_CLI_ADMIN_CA_<alias>` |

每个端点独立按以下优先级解析 CA：命令行参数 → 别名环境变量 → 全局环境变量 → 别名配置 → CLI 全局 Root CAs（flag → alias environment → global environment → alias configuration → CLI global Root CAs）。若某个端点未选择覆盖配置，该端点使用 CLI 全局 Root CAs（操作系统根证书加上 CLI 配置目录 `certs/CAs/` 下的 PEM 文件）。显式 CA 材料只替换对应端点的 CLI 全局 `CAs/` 证书池，同时保留操作系统根证书；S3 与 Admin 的 CA 信任绝不隐式继承自另一方。仅为其中一个端点设置覆盖时，另一个端点仍使用 CLI 全局 Root CAs。

选中但为空、不可读或 PEM 无效的 CA 路径会故障关闭（fail closed）。CLI 绝不回退到更低优先级来源或 CLI 全局 Root CAs。

CA 材料在客户端缓存查询之前解析，CA 指纹参与缓存键，因此使用不同 S3 或 Admin CA 配置的客户端不会错误共享缓存客户端。选中的 CA 应用于所有兼容的 HTTPS transport；S3 `caFile` 与调用方提供的不兼容 `Transport` 组合会被明确拒绝，绝不会被静默忽略。

执行 `openstor-cli alias set` 时，显式传入的 `--ca` 与 `--admin-ca` 路径会在本地校验为可读 PEM、解析为稳定的绝对路径，并仅在验证成功后持久化（`caFile` / `adminCAFile`），因此后续从其他工作目录使用该别名仍保持同一 CA。省略 `--api` 时，`alias set` 会使用解析后的 S3 CA（包括 `--ca`、`OPENSTOR_CLI_CA_<alias>` 与 `OPENSTOR_CLI_CA`，无效时故障关闭，且不把仅来自环境变量的 CA 路径写入 `config.json`）进行签名自动探测（signature auto-probe）；显式传入 `--api S3v4` 时跳过签名自动探测。`--admin-ca` 仅在本地校验为可读 PEM，不会探测 Admin 端点。临时的 `--ca`/`--admin-ca` 参数与环境变量按当前工作目录解析相对路径。

```sh
openstor-cli alias set store https://s3.example.com openstor "$OPENSTOR_ROOT_PASSWORD" \
  --admin-url https://admin.example.com \
  --ca /etc/openstor/s3-ca.pem \
  --admin-ca /etc/openstor/admin-ca.pem
```

当 S3/STS 使用私有 CA 时设置 `--ca`，当管理端点使用私有 CA 时设置 `--admin-ca`；两者使用不同 CA 时同时设置。

## OpenStor Console

浏览器产品是内嵌 [OpenStor Console](/topics/zh-cn-dashboard/)，一个纯 Next.js/React 静态前端，由单一 OpenStor 服务端通过可选的 `--console-address` 原生管理监听器在 `/openstor/console/` 下提供。不存在独立 Console 二进制、Docker 镜像、后端服务或通用 S3 代理。原生 root/IAM 登录使用 STS `AssumeRole` 一次，随后直接以短期 SigV4 凭据访问 S3/STS 与 Admin；OIDC 使用授权码与 PKCE 及一套原生浏览器流程。Console 不读取 CLI 别名或 CLI 配置文件，其配置使用 `OPENSTOR_CONSOLE_PUBLIC_URL`、`OPENSTOR_CONSOLE_S3_PUBLIC_URL`、`OPENSTOR_CONSOLE_SESSION_DURATION`、可选的 `OPENSTOR_CONSOLE_TRUSTED_PROXIES` 与 `OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT`；不读取旧 Dashboard、CLI 别名或 RustFS 前缀变量。

## OpenStor Go SDK

[openstor-sdk](https://github.com/openstor/openstor-sdk) 是一个基于 Apache-2.0 许可证的 Go 语言 S3 客户端，适用于 OpenStor 及其他 S3 兼容端点。它提供存储桶、对象、预签名 URL、生命周期、复制、通知以及 SSE 辅助功能。

`openstor-sdk` 与 `openstor-kits` 是内部库：它们没有独立的发布标签、构建产物、镜像或发布流程，其 `main` 分支 CI 是发布门禁。应用（`openstor` 与 `openstor-cli`）在各自 `go.mod` 中通过 Go 提交伪版本固定经过测试的库提交，并在发布证据与清单中记录经过测试的 SDK 与 kits 提交。Console 是通过版本、URL 与 SHA-256 固定的静态前端资源，不是第三个 Go 应用或运行时镜像。SDK 模块路径继续为 `github.com/openstor/openstor-sdk/v8`。请使用应用发布固定的伪版本，而不是依赖独立的 SDK 发布：

```sh
go get github.com/openstor/openstor-sdk/v8@<commit-pseudo-version>
```

依赖固定版本与校验和须使用全新的空 `GOMODCACHE`，对照已提交的 `go.sum` 与模块代理进行验证；不得依赖本地热缓存、工作区检出或其他仓库。

详见 [SDK README](https://github.com/openstor/openstor-sdk/blob/main/README.md) 与 [API 参考](https://github.com/openstor/openstor-sdk/blob/main/docs/API.md)。

### 现代 S3 客户端行为

现代 S3 契约在本次兼容性审查所针对的 OpenStor CLI 与 OpenStor SDK v8
功能提交中实现（详见 [S3 API 兼容性](/topics/zh-cn-s3-api-compatibility/)），并由内嵌 Console 前端直接消费。这些提交
由应用以 Go 提交伪版本（pseudo-version）固定，而不是通过独立的 SDK 发布或标签分发。
Go 模块代理只能提供已推送的提交；依赖这些 API 前，请核对实际使用的应用发布所固定的
伪版本及其 `go.sum` 条目。

在这些审查提交中，OpenStor CLI 与 SDK v8 支持默认
CRC64NVME/FULL_OBJECT、十种校验和算法、流式 trailer 完整性、50 TB 逻辑上限 /
5 TiB 单次 PUT / 5 GiB 分片 / 10,000 分片、分片 VersionId、`GetPart`、
`GetObjectAttributes`、条件复制/完成、批量删除逐项 ETag 与 event hold。普通 CLI
客户端保持 `TrailingHeaders` 关闭；显式校验和选项需要单独构造启用校验和的客户端，
且关闭校验和仅用于诊断而非必需配置。CLI `cp`、`mirror`、`retention set` 支持
`--event-hold` 与 `--event-hold-duration`，`retention info`/`stat` 显示有效状态；
内嵌 Console 保留标准 S3 Object Lock（保留与法律保留）和生命周期设置，并直接展示
服务端 S3/Admin 错误响应；OpenStor event hold、复制与 ILM 继续由 CLI、Admin API
或 S3 API 管理。
Console 直接使用 S3 SDK 与服务端限制，不存在独立后端上传限制配置。32 位 SDK 在
`GetObjectAttributes` 溢出平台 `int` 时返回明确错误；服务端发布仅面向 64 位平台。

## 其他客户端

- 使用路径风格（path-style）或虚拟主机风格（virtual-host-style）端点的 AWS CLI 与各类 SDK。
- 用于上传、下载、同步和挂载工作流的 rclone。
- 位于 `/openstor/admin/v3/...` 的 OpenStor 管理 API（Admin API），用于自动化管理。

通过代理或 Ingress 访问时，客户端与代理必须保留原始端点主机名和路径，以确保 AWS SigV4 签名有效。配置 `OPENSTOR_DOMAIN` 后，虚拟主机风格请使用 `https://<bucket>.<domain>`，路径风格请使用 `https://<endpoint>/<bucket>/<object>`。

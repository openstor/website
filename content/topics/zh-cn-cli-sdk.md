+++
title = "CLI 与 SDK"
description = "使用 openstor-cli、独立 OpenStor Dashboard、OpenStor Go SDK 或任意 S3 兼容客户端连接 OpenStor。"
+++

OpenStor 是 S3 兼容的对象存储服务端，因此任何支持 AWS SigV4 的 S3 客户端都可以与其连接。该项目同时维护纯命令行工具（CLI）、独立浏览器 Dashboard 以及 Go SDK。

## OpenStor CLI

[openstor-cli](https://github.com/openstor/openstor-cli) 是一个基于 Apache-2.0 许可证的命令行工具，涵盖存储桶、对象、版本控制、生命周期、IAM、复制与通知。CLI 发行版仅包含 `openstor-cli`，不再附带 console/dashboard 二进制、镜像或本地别名模式。

```sh
openstor-cli alias set local http://127.0.0.1:9000 openstor "$OPENSTOR_ROOT_PASSWORD"
openstor-cli ls local/
openstor-cli mb local/backups
openstor-cli cp ./data local/backups/
```

终端客户端配置见 [OpenStor CLI README](https://github.com/openstor/openstor-cli/blob/main/README.md)。

## OpenStor Dashboard

浏览器产品是位于 [openstor/dashboard](https://github.com/openstor/dashboard) 仓库中的独立 [OpenStor Dashboard](/topics/zh-cn-dashboard/)，以 `dashboard` 二进制与 `ghcr.io/openstor/dashboard` 镜像分发。它作为独立 HTTPS 服务运行，仅支持两种认证配置档案：原生 IAM 用户或 OIDC/STS 用户。它不读取 CLI 别名、CLI 配置文件或 `OPENSTOR_CLI_*` 变量；Dashboard 自有环境变量使用 `OPENSTOR_DASHBOARD_*`。OpenStor 服务端不内置 Web UI，CLI 也不再附带 Dashboard。

## OpenStor Go SDK

[openstor-sdk](https://github.com/openstor/openstor-sdk) 是一个基于 Apache-2.0 许可证的 Go 语言 S3 客户端，适用于 OpenStor 及其他 S3 兼容端点。它提供存储桶、对象、预签名 URL、生命周期、复制、通知以及 SSE 辅助功能。

`openstor-sdk` 与 `openstor-kits` 是内部库：它们没有独立的发布标签、构建产物、镜像或发布流程，其 `main` 分支 CI 是发布门禁。应用（`openstor`、`openstor-cli` 与 `dashboard`）在各自 `go.mod` 中通过 Go 提交伪版本固定经过测试的库提交，并在发布证据与清单中记录经过测试的 SDK 与 kits 提交。SDK 模块路径继续为 `github.com/openstor/openstor-sdk/v8`。请使用应用发布固定的伪版本，而不是依赖独立的 SDK 发布：

```sh
go get github.com/openstor/openstor-sdk/v8@<commit-pseudo-version>
```

依赖固定版本与校验和须使用全新的空 `GOMODCACHE`，对照已提交的 `go.sum` 与模块代理进行验证；不得依赖本地热缓存、工作区检出或其他仓库。

详见 [SDK README](https://github.com/openstor/openstor-sdk/blob/main/README.md) 与 [API 参考](https://github.com/openstor/openstor-sdk/blob/main/docs/API.md)。

### 现代 S3 客户端行为

现代 S3 契约在本次兼容性审查所针对的 OpenStor CLI、Dashboard 与 OpenStor SDK v8
功能提交中实现，详见 [S3 API 兼容性](/topics/zh-cn-s3-api-compatibility/)。这些提交
由应用以 Go 提交伪版本（pseudo-version）固定，而不是通过独立的 SDK 发布或标签分发。
Go 模块代理只能提供已推送的提交；依赖这些 API 前，请核对实际使用的应用发布所固定的
伪版本及其 `go.sum` 条目。

在这些审查提交中，OpenStor CLI/Dashboard 与 SDK v8 支持默认
CRC64NVME/FULL_OBJECT、十种校验和算法、流式 trailer 完整性、50 TB 逻辑上限 /
5 TiB 单次 PUT / 5 GiB 分片 / 10,000 分片、分片 VersionId、`GetPart`、
`GetObjectAttributes`、条件复制/完成、批量删除逐项 ETag 与 event hold。普通 CLI
客户端保持 `TrailingHeaders` 关闭；显式校验和选项需要单独构造启用校验和的客户端，
且关闭校验和仅用于诊断而非必需配置。CLI `cp`、`mirror`、`retention set` 支持
`--event-hold` 与 `--event-hold-duration`，`retention info`/`stat` 显示有效状态；
Dashboard 返回类型化的用户可读错误，且不提供 Object Lock/复制/ILM 管理页面。Dashboard
限制独立：浏览器上传默认 1 GiB、可配置至 5 GiB（16 MiB 有界分片），存储客户端上限
5 GiB，重命名/复制硬上限 5 GiB。32 位 SDK 在 `GetObjectAttributes` 溢出平台 `int`
时返回明确错误；服务端发布仅面向 64 位平台。

## 其他客户端

- 使用路径风格（path-style）或虚拟主机风格（virtual-host-style）端点的 AWS CLI 与各类 SDK。
- 用于上传、下载、同步和挂载工作流的 rclone。
- 位于 `/openstor/admin/v3/...` 的 OpenStor 管理 API（Admin API），用于自动化管理。

通过代理或 Ingress 访问时，客户端与代理必须保留原始端点主机名和路径，以确保 AWS SigV4 签名有效。配置 `OPENSTOR_DOMAIN` 后，虚拟主机风格请使用 `https://<bucket>.<domain>`，路径风格请使用 `https://<endpoint>/<bucket>/<object>`。

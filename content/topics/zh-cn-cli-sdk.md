+++
title = "CLI 与 SDK"
description = "使用 openstor-cli、OpenStor 控制台、OpenStor Go SDK 或任意 S3 兼容客户端连接 OpenStor。"
+++

OpenStor 是 S3 兼容的对象存储服务端，因此任何支持 AWS SigV4 的 S3 客户端都可以与其连接。该项目同时维护了带有本地浏览器控制台的命令行工具（CLI）以及 Go SDK。

## OpenStor CLI 与控制台

[openstor-cli](https://github.com/openstor/openstor-cli) 是一个基于 Apache-2.0 许可证的命令行管理工具，涵盖存储桶、对象、版本控制、生命周期、IAM、复制、通知以及本地浏览器控制台访问。

```sh
openstor-cli alias set local http://127.0.0.1:9000 openstor "$OPENSTOR_ROOT_PASSWORD"
openstor-cli ls local/
openstor-cli mb local/backups
openstor-cli cp ./data local/backups/
```

浏览器控制台是同一仓库中独立的 `openstor-console` 二进制文件；服务端本身不内置 Web UI。详见 [OpenStor CLI README](https://github.com/openstor/openstor-cli/blob/main/README.md) 及其[控制台指南](https://github.com/openstor/openstor-cli/blob/main/docs/console.md)。

## OpenStor Go SDK

[openstor-sdk](https://github.com/openstor/openstor-sdk) 是一个基于 Apache-2.0 许可证的 Go 语言 S3 客户端，适用于 OpenStor 及其他 S3 兼容端点。它提供存储桶、对象、预签名 URL、生命周期、复制、通知以及 SSE 辅助功能。

```sh
go get github.com/openstor/openstor-sdk/v8
```

详见 [SDK README](https://github.com/openstor/openstor-sdk/blob/main/README.md) 与 [API 参考](https://github.com/openstor/openstor-sdk/blob/main/docs/API.md)。

## 其他客户端

- 使用路径风格（path-style）或虚拟主机风格（virtual-host-style）端点的 AWS CLI 与各类 SDK。
- 用于上传、下载、同步和挂载工作流的 rclone。
- 位于 `/openstor/admin/v3/...` 的 OpenStor 管理 API（Admin API），用于自动化管理。

通过代理或 Ingress 访问时，客户端与代理必须保留原始端点主机名和路径，以确保 AWS SigV4 签名有效。配置 `OPENSTOR_DOMAIN` 后，虚拟主机风格请使用 `https://<bucket>.<domain>`，路径风格请使用 `https://<endpoint>/<bucket>/<object>`。

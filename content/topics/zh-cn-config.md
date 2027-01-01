+++
title = "OpenStor 配置"
description = "OpenStor 服务端从本地 .openstor.sys/config/config.json 或 OPENSTOR 环境变量读取配置。未知配置子系统或无效键会明确报错，不会被静默忽略。"
+++

OpenStor 服务端从本地 `.openstor.sys/config/config.json` 或 `OPENSTOR_*` 环境变量读取配置。未知配置子系统或无效键会明确报错，不会被静默忽略。

支持的配置子系统包括：

- `region`、`credentials`、`api`、`storage_class`、`compression`
- `identity_openid`
- `logger_webhook`、`audit_webhook`
- `notify_webhook`（仅 Webhook）
- `heal`、`scanner`

保留的环境变量统一使用 `OPENSTOR_*` 前缀。已移除的旧别名与配置迁移不再接受。SSE-KMS、外部 KMS、Gateway、LDAP、OPA、etcd/DNS 联邦、Disk Cache、SigV2 与非 Webhook 通知驱动均不属于 OpenStor。

S3/STS 监听器由 `--address` 配置。可选的 `--console-address`（端口须不同于 `--address`）启动一个原生管理监听器，提供位于 `/openstor/admin/v3/...` 的 Admin API、位于 `/openstor/console/` 的内嵌 [OpenStor Console](/topics/zh-cn-dashboard/)、位于 `/openstor/console/api/oidc/*` 的 OIDC 浏览器路由，以及位于 `/openstor/console/runtime-config.json` 的运行时引导。`--console-certs-dir` 可选地为该管理监听器提供独立证书目录，并要求同时设置 `--console-address`。未设置 `--console-address` 时不存在管理监听器、Admin API 或 Console。Console 配置使用 `OPENSTOR_CONSOLE_PUBLIC_URL`、`OPENSTOR_CONSOLE_S3_PUBLIC_URL`、`OPENSTOR_CONSOLE_SESSION_DURATION`、可选的 `OPENSTOR_CONSOLE_TRUSTED_PROXIES` 以及 `OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT`；不读取旧 Dashboard、CLI 别名或 RustFS 前缀环境变量。启动示例见[项目 README](https://github.com/openstor/openstor/blob/main/README_zh_CN.md)。

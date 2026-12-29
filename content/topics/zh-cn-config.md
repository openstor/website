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

管理监听器由 `--address` 与可选的 `--admin-address`（端口须不同于 `--address`）配置；`--admin-certs-dir` 为该监听器提供独立证书目录，并要求同时设置 `--admin-address`。Admin API 位于 `/openstor/admin/v3/...`。服务端不内置 Web UI，Admin 监听器也不是浏览器界面；浏览器访问请使用通过 HTTPS 运行的独立 [OpenStor Dashboard](/topics/zh-cn-dashboard/)。启动示例见[项目 README](https://github.com/openstor/openstor/blob/main/README_zh_CN.md)。

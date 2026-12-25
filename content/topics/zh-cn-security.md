+++
title = "OpenStor 服务端加密"
description = "OpenStor 仅支持本地服务端加密，包括 SSE-C 与 SSE-S3（AES256），已移除 SSE-KMS 与外部 KMS 连接器。"
+++

OpenStor 仅支持本地服务端加密：

- **SSE-C**：客户端在请求头中提供 AES-256 客户密钥及其 MD5 校验和。该密钥不会被持久化存储。
- **SSE-S3 (`AES256`)**：服务端使用本地对象密钥加密对象，该对象密钥由通过 `OPENSTOR_KMS_MASTER_KEY`（格式为 `KEY_ID:64_HEX_CHARS`）配置的本地主密钥进行封装保护。存储桶默认加密仅接受 `AES256`。

SSE-KMS 以及外部 KMS 连接器（Vault、KES 或其他服务）已被移除。使用 `aws:kms`、任意 `aws:kms:*` 变体、未知算法，或使用仅限 KMS 的请求头（例如 `X-Amz-Server-Side-Encryption-Aws-Kms-Key-Id` 和 `X-Amz-Server-Side-Encryption-Context`）的请求，都会在发生任何对象或元数据写入之前返回 `501 NotImplemented` 并被拒绝。POST 策略表单和存储桶默认加密中的 KMS 字段同样会被以相同方式拒绝。

OpenStor 还使用该本地主密钥对远程存储桶目标元数据进行信封加密。AWS SigV4 是唯一支持的请求签名版本。

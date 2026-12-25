+++
title = "OpenStor STS（安全令牌服务）"
description = "OpenStor 通过 S3 STS API 支持临时凭据，包括结合 OIDC 提供商的 AssumeRoleWithWebIdentity、AssumeRoleWithClientGrants 以及原生 AssumeRole。"
+++

OpenStor 通过 S3 STS（安全令牌服务）API 支持临时凭据：

- 配合在 `identity_openid` 下配置的 OIDC 提供商使用 `AssumeRoleWithWebIdentity` 和 `AssumeRoleWithClientGrants`
- 原生 `AssumeRole`

请先配置 OIDC 和 OpenStor 服务端，然后使用[OpenID 身份提供商](/topics/zh-cn-security/)或[客户端凭证授权（Client Grants）](/topics/zh-cn-sts-client-grants/)中描述的 STS 端点。原生 IAM 用户、用户组和策略可通过位于 `/openstor/admin/v3/...` 的 Admin API 或 `openstor-cli admin` 进行配置。

`AssumeRoleWithLDAPIdentity` 已被移除。包含该操作的请求将被拒绝，并返回 HTTP 400 `InvalidParameterValue`。网关及基于 etcd 的 STS 文档属于历史内容，不属于 OpenStor。

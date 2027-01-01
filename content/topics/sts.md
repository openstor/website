+++
title = "OpenStor STS"
description = "OpenStor supports temporary credentials through the S3 STS API:"
+++

OpenStor supports temporary credentials through the S3 STS API:

- `AssumeRoleWithWebIdentity` and `AssumeRoleWithClientGrants` with OIDC providers configured under `identity_openid`
- Native `AssumeRole` for root and native IAM callers

Temporary credentials use one lifetime rule: default 3600 seconds, allowed range 900–43200 seconds, out-of-range rejection without clamping, and omitted direct WebIdentity duration defaults to 3600 seconds. The optional embedded Console uses the same STS issuance path and parent-scoped active-session cap (`OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT`, default 64).

Configure OIDC and the OpenStor server first, then use the STS endpoint described in [OpenID identity providers](/topics/security/) or [Client Grants](/topics/sts-client-grants/). Configure native IAM users, groups, and policies with the Admin API at `/openstor/admin/v3/...` or `openstor-cli admin`.

`AssumeRoleWithLDAPIdentity` is removed. Requests with that action are rejected with HTTP 400 `InvalidParameterValue`. Gateway and etcd-based STS documentation is historical and not part of OpenStor.

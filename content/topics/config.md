+++
title = "OpenStor configuration"
description = "OpenStor server configuration is loaded from the local config file under .openstor.sys/config/config.json or from OPENSTOR environment variables. Unknown configuration..."
+++

OpenStor server configuration is loaded from the local config file under `.openstor.sys/config/config.json` or from `OPENSTOR_*` environment variables. Unknown configuration subsystems or invalid keys fail explicitly instead of being ignored.

Supported configuration subsystems include:

- `region`, `credentials`, `api`, `storage_class`, `compression`
- `identity_openid`
- `logger_webhook`, `audit_webhook`
- `notify_webhook` (Webhook only)
- `heal`, `scanner`

Retained environment variables use the `OPENSTOR_*` prefix. Removed legacy aliases and configuration migrations are not accepted. SSE-KMS, external KMS, Gateway, LDAP, OPA, etcd/DNS federation, Disk Cache, SigV2, and non-Webhook notification drivers are not part of OpenStor.

The S3/STS listener is configured with `--address`. The optional `--console-address` (a different port from `--address`) starts one native management listener that serves the Admin API at `/openstor/admin/v3/...`, the embedded [OpenStor Console](/topics/dashboard/) under `/openstor/console/`, OIDC browser routes under `/openstor/console/api/oidc/*`, and the runtime bootstrap at `/openstor/console/runtime-config.json`. `--console-certs-dir` optionally supplies a dedicated certificate directory for that management listener and requires `--console-address`. Without `--console-address` there is no management listener, Admin API, or Console. Console configuration uses `OPENSTOR_CONSOLE_PUBLIC_URL`, `OPENSTOR_CONSOLE_S3_PUBLIC_URL`, `OPENSTOR_CONSOLE_SESSION_DURATION`, optional `OPENSTOR_CONSOLE_TRUSTED_PROXIES`, and `OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT`; legacy Dashboard, CLI-alias, and RustFS-prefixed environment variables are not read. See the [project README](https://github.com/openstor/openstor/blob/main/README.md) for startup examples.

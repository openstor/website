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

The management listener is configured with `--address` and optionally `--admin-address` (a different port from `--address`); `--admin-certs-dir` gives that listener a separate certificate directory and requires `--admin-address`. Its API is served at `/openstor/admin/v3/...`. The server has no embedded web UI, and the Admin listener is not a browser UI; browser access uses the standalone [OpenStor Dashboard](/topics/dashboard/) over HTTPS. See the [project README](https://github.com/openstor/openstor/blob/main/README.md) for startup examples.

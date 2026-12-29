+++
title = "OpenStor Dashboard"
description = "Run the standalone OpenStor Dashboard with native IAM or OIDC login over HTTPS, explicit dashboard flags, and independent user sessions."
+++

OpenStor Dashboard is the standalone browser management application for OpenStor. It lives in the independent [openstor/dashboard](https://github.com/openstor/dashboard) repository, ships as the `dashboard` binary, and is published as the `ghcr.io/openstor/dashboard` image.

The dashboard is separate from the OpenStor server and from `openstor-cli`:

- The server has no embedded or legacy web UI. Its optional Admin listener uses `--admin-address` and `--admin-certs-dir` and serves only the `/openstor/admin/v3/...` management API.
- The CLI is a pure command-line tool. CLI releases ship only `openstor-cli` and no longer contain a console or dashboard binary, image, or alias mode.
- The dashboard does not read CLI aliases, `$HOME/.openstor-cli/config.json`, or any other CLI configuration file. There is no `local` authentication profile, `--alias` flag, or `--config-dir` compatibility mode.
- Dashboard-owned environment variables use the `OPENSTOR_DASHBOARD_*` prefix. The dashboard does not read `OPENSTOR_CLI_*` variables.

## Docker Compose full-stack quickstart

For a local-development server plus dashboard stack, use the [Docker Compose full-stack quickstart](/topics/quickstart/). It starts the HTTPS OpenStor server, generates a local development CA, provisions a dedicated dashboard IAM user with `ghcr.io/openstor/openstor-cli`, and runs this dashboard with `--auth-mode native`, `--s3-url https://openstor:9444`, `--admin-url https://openstor:9445`, `--s3-ca` and `--admin-ca` set to the development CA, `--public-url https://localhost:9443`, `--allow-writes`, `--allow-sharing`, and `--share-url https://localhost:9444`. All published ports bind to `127.0.0.1` only. The example uses a self-signed CA and broad local-development IAM permissions; trust the exported CA only for local development and never use the example in production. Remove `--allow-writes`, `--allow-sharing`, and `--share-url` to keep the dashboard read-only.

## Authentication profiles

The dashboard supports exactly two authentication profiles, both over HTTPS:

- `native` (default): independent native IAM users sign in over HTTPS with their own enabled IAM access key and secret. Each browser gets an isolated session. The dashboard is read-only by default; `--allow-writes` enables confirmed storage writes/settings and protocol-protected native IAM changes.
- `oidc`: independent OIDC/STS users sign in through a fixed HTTPS identity provider. The administrator supplies the issuer, client ID, browser HTTPS origin/callback, and actual S3/Admin HTTPS URLs with independent CA trust. Each browser user receives their own server-issued STS credentials and permissions. OIDC IAM management remains read-only even with `--allow-writes`.

Both profiles require an HTTPS `--public-url`, browser `--tls-cert` and `--tls-key`, and fixed HTTPS storage/management endpoints. Plain HTTP requests, insecure endpoints, and unknown legacy profiles are rejected. The session lifetime is configurable with `--session-ttl` from 1 minute to 24 hours (default 30 minutes).

For OIDC, register the callback URL `<public-url>/api/oidc/callback` with the identity provider. The issuer must be HTTPS and must use a different origin from the storage and management endpoints. A confidential-client secret is read from a private regular file via `--oidc-client-secret-file` (POSIX permissions, at most 4096 bytes); leave it unset for a public client.

## Flags

The dashboard configures the running service with explicit flags:

| Flag | Default | Purpose |
| --- | --- | --- |
| `--auth-mode` | `native` | Select `native` IAM or `oidc` login |
| `--s3-url` | required | Fixed HTTPS storage root URL |
| `--s3-ca` | unset | S3 PEM CA file |
| `--admin-url` | `--s3-url` | Independent OpenStor management root URL |
| `--admin-ca` | unset | Independent management PEM CA file |
| `--public-url` | required | Browser HTTPS origin |
| `--address` | `127.0.0.1:9090` | Literal IP and port for the browser listener |
| `--tls-cert` | required | Browser HTTPS certificate PEM |
| `--tls-key` | required | Browser HTTPS private key PEM |
| `--data-dir` | `$HOME/.openstor-dashboard` | Writable application data directory |
| `--session-ttl` | `30m` | Session lifetime for native and OIDC login (`1m` to `24h`) |
| `--allow-writes` | `false` | Enable confirmed storage writes/settings and protocol-protected native IAM changes |
| `--allow-sharing` | `false` | Enable explicitly requested time-limited download links |
| `--share-url` | unset | HTTPS S3 root URL reachable by download-link recipients; required with `--allow-sharing` |
| `--archive-dir` | system temporary directory | Temporary directory for complete ZIP downloads |
| `--max-upload-size` | 1 GiB (`1073741824`) | Maximum file size in bytes (`1` to `5368709120`) |
| `--max-archive-size` | 5 GiB (`5368709120`) | Maximum source bytes in one archive (`1` to `5368709120`) |
| `--version` | | Print version and exit |

OIDC-only flags:

| Flag | Purpose |
| --- | --- |
| `--oidc-issuer` | Fixed HTTPS identity provider issuer |
| `--oidc-client-id` | Identity provider client ID |
| `--oidc-ca` | Identity provider PEM CA file |
| `--oidc-client-secret-file` | Private file containing a confidential client secret |

Management URLs are root URLs without `/openstor/` or `/openstor/admin/v3`. The dashboard uses `--admin-url` for management calls when the server exposes a separate Admin listener via `--admin-address`; `--admin-certs-dir` configures that server listener's separate certificate directory.

## Runtime naming and state

| Item | Value |
| --- | --- |
| Dashboard environment prefix | `OPENSTOR_DASHBOARD_*` |
| Session cookies | `openstor_dashboard_session` / `__Host-openstor_dashboard_session` |
| OIDC login binding cookie | `__Host-openstor_oidc_binding` |
| Default data directory | `$HOME/.openstor-dashboard` (private permissions, `0700`) |
| Archive temporary prefix | `openstor-dashboard-archive-*.zip` |
| SDK application name | `openstor-dashboard` |

The dashboard never uses `OPENSTOR_CLI_*` variables, CLI alias configuration, or a shared CLI configuration volume. The HTTPS listener issues the `__Host-` session cookie form and rejects requests that do not arrive over TLS.

## Native IAM example

```sh
dashboard --auth-mode native \
  --s3-url https://s3.example.com \
  --admin-url https://admin.example.com \
  --public-url https://dashboard.example.com \
  --address 127.0.0.1:9090 \
  --tls-cert /etc/openstor-dashboard/tls.crt \
  --tls-key /etc/openstor-dashboard/tls.key
```

Add `--s3-ca` and `--admin-ca` when the storage or management endpoints use private CAs. Use `--allow-writes` only when confirmed storage and native IAM changes are intended.

## OIDC example

```sh
dashboard --auth-mode oidc \
  --oidc-issuer https://idp.example.com/realms/openstor \
  --oidc-client-id openstor-dashboard \
  --oidc-client-secret-file /run/secrets/openstor-dashboard-oidc-secret \
  --s3-url https://s3.example.com \
  --admin-url https://admin.example.com \
  --public-url https://dashboard.example.com \
  --address 127.0.0.1:9090 \
  --tls-cert /etc/openstor-dashboard/tls.crt \
  --tls-key /etc/openstor-dashboard/tls.key
```

Register `https://dashboard.example.com/api/oidc/callback` with the identity provider. Use the same commands with `--auth-mode` omitted for the default native profile, or with explicit flags in deployment recipes. See the [openstor/dashboard repository](https://github.com/openstor/dashboard) for source and release artifacts.

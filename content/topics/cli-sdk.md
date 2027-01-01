+++
title = "CLI and SDK"
description = "Use openstor-cli, the embedded OpenStor Console, the OpenStor Go SDK, or any S3-compatible client with OpenStor."
+++

OpenStor is an S3-compatible server, so any S3 client that supports AWS SigV4 can connect to it. The project also maintains a pure command-line CLI, the embedded browser Console served by the server, and a Go SDK.

## OpenStor CLI

[openstor-cli](https://github.com/openstor/openstor-cli) is an Apache-2.0 command-line tool for buckets, objects, versioning, lifecycle, IAM, replication, and notifications. CLI releases ship `openstor-cli` only; the Console is an embedded static frontend in the server, not a CLI release artifact or local alias mode.

```sh
openstor-cli alias set local http://127.0.0.1:9000 openstor "$OPENSTOR_ROOT_PASSWORD"
openstor-cli ls local/
openstor-cli mb local/backups
openstor-cli cp ./data local/backups/
```

See the [OpenStor CLI README](https://github.com/openstor/openstor-cli/blob/main/README.md) for terminal client configuration.

### Endpoint TLS and CA configuration {#cli-endpoint-ca}

OpenStor CLI remains a CLI-only client. It adds no Console pages, browser/OIDC login, frontend assets, Console APIs, Console-specific commands, or Console release behavior, and it never reads Console settings.

The S3/STS endpoint and the separate Admin/management endpoint have symmetric, independent CA overrides:

| Endpoint | Flag | Alias JSON key | Global environment | Alias environment |
| --- | --- | --- | --- | --- |
| S3/STS | `--ca` | `caFile` | `OPENSTOR_CLI_CA` | `OPENSTOR_CLI_CA_<alias>` |
| Admin | `--admin-ca` | `adminCAFile` | `OPENSTOR_CLI_ADMIN_CA` | `OPENSTOR_CLI_ADMIN_CA_<alias>` |

For each endpoint independently, the CA resolution precedence is: command flag → alias environment variable → global environment variable → alias configuration → CLI global Root CAs. When no override is selected for an endpoint, that endpoint uses CLI global Root CAs (OS system roots plus PEM files under the CLI configuration directory's `certs/CAs/`). Explicit CA material replaces the CLI global `CAs/` pool only for its endpoint while still retaining OS system roots; S3 and Admin CA trust never implicitly inherit from each other. If only one endpoint has an override, the other still uses CLI global Root CAs.

A selected CA path that is empty, unreadable, or invalid PEM fails closed. The CLI never falls through to a lower-priority source or to CLI global Root CAs.

CA material is resolved before client-cache lookup, and a CA fingerprint is included in cache keys so different S3 or Admin CA configurations cannot share a cached client. The selected CA applies to every compatible HTTPS transport; an S3 `caFile` combined with an incompatible caller-supplied `Transport` is rejected explicitly rather than silently ignored.

During `openstor-cli alias set`, explicit `--ca` and `--admin-ca` paths are validated locally as readable PEM, resolved to stable absolute paths, and persisted (`caFile` / `adminCAFile`) only after validation succeeds so later use of the alias from another working directory keeps the same CA. When `--api` is omitted, `alias set` performs S3 signature auto-probing using the resolved S3 CA (including `--ca`, `OPENSTOR_CLI_CA_<alias>`, and `OPENSTOR_CLI_CA` with fail-closed validation, without persisting environment-only CA paths into `config.json`); passing `--api S3v4` skips signature auto-probing. `--admin-ca` is validated locally as readable PEM without probing the Admin endpoint. Temporary `--ca`/`--admin-ca` overrides and environment variables resolve relative paths against the current working directory.

```sh
openstor-cli alias set store https://s3.example.com openstor "$OPENSTOR_ROOT_PASSWORD" \
  --admin-url https://admin.example.com \
  --ca /etc/openstor/s3-ca.pem \
  --admin-ca /etc/openstor/admin-ca.pem
```

Set `--ca` when S3/STS uses a private CA and `--admin-ca` when the management endpoint uses one; set both when they use different CAs.

## OpenStor Console

The browser product is the embedded [OpenStor Console](/topics/dashboard/), a pure Next.js/React static frontend served by the single OpenStor server through its optional `--console-address` native management listener under `/openstor/console/`. There is no standalone Console binary, Docker image, backend service, or generic S3 proxy. Native root/IAM login uses STS `AssumeRole` once and then talks directly to S3/STS and Admin with short-lived SigV4 credentials; OIDC uses authorization code with PKCE and one native browser flow. The Console does not read CLI aliases or CLI configuration files. Its own settings use `OPENSTOR_CONSOLE_PUBLIC_URL`, `OPENSTOR_CONSOLE_S3_PUBLIC_URL`, `OPENSTOR_CONSOLE_SESSION_DURATION`, optional `OPENSTOR_CONSOLE_TRUSTED_PROXIES`, and `OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT`; legacy Dashboard, CLI-alias, and RustFS-prefixed variables are not read.

## OpenStor Go SDK

[openstor-sdk](https://github.com/openstor/openstor-sdk) is an Apache-2.0 S3 client for Go, wired for OpenStor and other S3-compatible endpoints. It covers buckets, objects, presigned URLs, lifecycle, replication, notifications, and SSE helpers.

`openstor-sdk` and `openstor-kits` are internal libraries: they have no independent release tags, artifacts, images, or release workflow, and CI on `main` is their release gate. The applications (`openstor` and `openstor-cli`) pin the tested library commits with Go commit pseudo-versions in `go.mod` and record the tested SDK and kits commits in their release evidence and manifests. The Console is a static frontend asset pinned by version, URL, and SHA-256 in the OpenStor release evidence/input, not a third Go application or runtime image. The SDK module path remains `github.com/openstor/openstor-sdk/v8`. Consume the application release's pinned pseudo-version rather than expecting a standalone SDK release:

```sh
go get github.com/openstor/openstor-sdk/v8@<commit-pseudo-version>
```

Verify dependency pins and checksums from a fresh empty `GOMODCACHE` against the committed `go.sum` and module proxy; do not rely on a warm local cache, workspace checkout, or another repository.

See the [SDK README](https://github.com/openstor/openstor-sdk/blob/main/README.md) and [API reference](https://github.com/openstor/openstor-sdk/blob/main/docs/API.md).

### Modern S3 client behavior

The modern S3 contract is implemented at the reviewed OpenStor CLI and
OpenStor SDK v8 feature commits described in
[S3 API compatibility](/topics/s3-api-compatibility/), and consumed by the embedded Console frontend. These commits are pinned by
the applications as Go commit pseudo-versions, not published as independent SDK
releases or tags. A Go module proxy can only serve a commit that has been pushed;
verify the pseudo-version pinned by the application release you consume and its
`go.sum` entries before relying on these APIs.

- **Checksums and streaming integrity:** the server verifies header and trailer
  checksums over decoded bytes, adopts default CRC64NVME/FULL_OBJECT for new
  uploads, and supports the ten-algorithm matrix. Ordinary CLI clients keep
  `TrailingHeaders` disabled; explicit checksum options require a separately
  constructed checksum-enabled SDK client and fail before dispatch on an
  ordinary client. Disabling checksums is diagnostic only and never required
  server configuration.
- **Limits:** CLI clients use the exact decimal 50 TB logical object ceiling
  (`50_000_000_000_000`), 5 TiB single-PUT limit, 5 GiB part limit, 10,000 parts,
  and 5 MiB minimum part size through SDK `UploadLimits`. The SDK keeps a 5 TiB
  unknown-size memory-estimation default. The embedded Console uses direct S3
  SDK calls and server limits without a separate backend upload-limit
  configuration; use a multipart S3 client for larger data.
- **New operations:** the SDK exposes `GetPart`, `GetObjectAttributes`,
  `ListDirectoryBuckets`/ListBuckets pagination, multipart VersionId (including
  additive initiation/abort result APIs), conditional copy/completion, bulk
  delete per-item ETag options, and Object Lock event-hold request/response
  models. Completed `GetPart` requires upload identity state; pre-change uploads
  without it are rejected rather than guessed, and SSE-C `GetPart` is rejected.
- **Event hold and retention:** CLI `cp`, `mirror`, and `retention set` accept
  `--event-hold` and `--event-hold-duration` (days or years with server-matching
  validation); `retention info`/`stat` display effective event-hold state and
  bucket defaults. The embedded Console retains standard S3 Object Lock
  (retention and legal hold) and lifecycle settings and surfaces server S3/Admin
  error responses directly; OpenStor event hold, replication, and ILM remain
  managed with the CLI, Admin API, or S3 APIs.
- **32-bit clients:** server releases target 64-bit platforms. SDK
  `GetObjectAttributes` detects values exceeding platform `int` and returns an
  explicit error instead of overflowing on 32-bit builds.

See [server limits](/topics/limits/), [Object Lock and retention](/topics/retention/),
[bucket replication](/topics/replication/), and [versioning](/topics/versioning/).

## Other clients

- AWS CLI and SDKs using path-style or virtual-host-style endpoints.
- rclone for upload, download, sync, and mount workflows.
- The OpenStor Admin API at `/openstor/admin/v3/...` for administration automation.

Clients must preserve the endpoint host and path when using a proxy or ingress so SigV4 signatures remain valid. When `OPENSTOR_DOMAIN` is configured, use `https://<bucket>.<domain>` for virtual-host style or `https://<endpoint>/<bucket>/<object>` for path style.

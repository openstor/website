+++
title = "CLI and SDK"
description = "Use openstor-cli, the standalone OpenStor Dashboard, the OpenStor Go SDK, or any S3-compatible client with OpenStor."
+++

OpenStor is an S3-compatible server, so any S3 client that supports AWS SigV4 can connect to it. The project also maintains a pure command-line CLI, a standalone browser dashboard, and a Go SDK.

## OpenStor CLI

[openstor-cli](https://github.com/openstor/openstor-cli) is an Apache-2.0 command-line tool for buckets, objects, versioning, lifecycle, IAM, replication, and notifications. CLI releases ship `openstor-cli` only; they no longer contain a console or dashboard binary, image, or local alias mode.

```sh
openstor-cli alias set local http://127.0.0.1:9000 openstor "$OPENSTOR_ROOT_PASSWORD"
openstor-cli ls local/
openstor-cli mb local/backups
openstor-cli cp ./data local/backups/
```

See the [OpenStor CLI README](https://github.com/openstor/openstor-cli/blob/main/README.md) for terminal client configuration.

## OpenStor Dashboard

The browser product is the independent [OpenStor Dashboard](/topics/dashboard/) in the [openstor/dashboard](https://github.com/openstor/dashboard) repository, distributed as the `dashboard` binary and `ghcr.io/openstor/dashboard` image. It runs as a standalone HTTPS service with exactly two authentication profiles: native IAM users or OIDC/STS users. It does not read CLI aliases, CLI configuration files, or `OPENSTOR_CLI_*` variables; dashboard-owned environment variables use `OPENSTOR_DASHBOARD_*`. The OpenStor server has no embedded web UI, and the CLI no longer ships the dashboard.

## OpenStor Go SDK

[openstor-sdk](https://github.com/openstor/openstor-sdk) is an Apache-2.0 S3 client for Go, wired for OpenStor and other S3-compatible endpoints. It covers buckets, objects, presigned URLs, lifecycle, replication, notifications, and SSE helpers.

`openstor-sdk` and `openstor-kits` are internal libraries: they have no independent release tags, artifacts, images, or release workflow, and CI on `main` is their release gate. The applications (`openstor`, `openstor-cli`, and `dashboard`) pin the tested library commits with Go commit pseudo-versions in `go.mod` and record the tested SDK and kits commits in their release evidence and manifests. The SDK module path remains `github.com/openstor/openstor-sdk/v8`. Consume the application release's pinned pseudo-version rather than expecting a standalone SDK release:

```sh
go get github.com/openstor/openstor-sdk/v8@<commit-pseudo-version>
```

Verify dependency pins and checksums from a fresh empty `GOMODCACHE` against the committed `go.sum` and module proxy; do not rely on a warm local cache, workspace checkout, or another repository.

See the [SDK README](https://github.com/openstor/openstor-sdk/blob/main/README.md) and [API reference](https://github.com/openstor/openstor-sdk/blob/main/docs/API.md).

### Modern S3 client behavior

The modern S3 contract is implemented at the reviewed OpenStor CLI, Dashboard, and
OpenStor SDK v8 feature commits described in
[S3 API compatibility](/topics/s3-api-compatibility/). These commits are pinned by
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
  unknown-size memory-estimation default. Dashboard limits remain independent:
  the browser upload defaults to **1 GiB**, is configurable up to **5 GiB**, uses
  bounded 16 MiB parts; the storage client upload ceiling is **5 GiB** and the
  rename/copy ceiling is **5 GiB**. Use a multipart S3 client for larger data.
- **New operations:** the SDK exposes `GetPart`, `GetObjectAttributes`,
  `ListDirectoryBuckets`/ListBuckets pagination, multipart VersionId (including
  additive initiation/abort result APIs), conditional copy/completion, bulk
  delete per-item ETag options, and Object Lock event-hold request/response
  models. Completed `GetPart` requires upload identity state; pre-change uploads
  without it are rejected rather than guessed, and SSE-C `GetPart` is rejected.
- **Event hold and retention:** CLI `cp`, `mirror`, and `retention set` accept
  `--event-hold` and `--event-hold-duration` (days or years with server-matching
  validation); `retention info`/`stat` display effective event-hold state and
  bucket defaults. Dashboard maps Object Lock/event-hold, conditional-delete, and
  checksum failures to safe typed user-readable errors and does not expose raw
  upstream details. Dashboard has no dedicated Object Lock, replication, or ILM
  management page; use the CLI or S3 APIs.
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

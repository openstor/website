+++
title = "CLI and SDK"
description = "Use openstor-cli, the OpenStor Console, the OpenStor Go SDK, or any S3-compatible client with OpenStor."
+++

OpenStor is an S3-compatible server, so any S3 client that supports AWS SigV4 can connect to it. The project also maintains a CLI with a local browser console and a Go SDK.

## OpenStor CLI and Console

[openstor-cli](https://github.com/openstor/openstor-cli) is an Apache-2.0 command-line cockpit for buckets, objects, versioning, lifecycle, IAM, replication, notifications, and local browser console access.

```sh
openstor-cli alias set local http://127.0.0.1:9000 openstor "$OPENSTOR_ROOT_PASSWORD"
openstor-cli ls local/
openstor-cli mb local/backups
openstor-cli cp ./data local/backups/
```

The browser console is the separate `openstor-console` binary in the same repository; the server does not embed a web UI. See the [OpenStor CLI README](https://github.com/openstor/openstor-cli/blob/main/README.md) and its [console guide](https://github.com/openstor/openstor-cli/blob/main/docs/console.md).

## OpenStor Go SDK

[openstor-sdk](https://github.com/openstor/openstor-sdk) is an Apache-2.0 S3 client for Go, wired for OpenStor and other S3-compatible endpoints. It covers buckets, objects, presigned URLs, lifecycle, replication, notifications, and SSE helpers.

```sh
go get github.com/openstor/openstor-sdk/v8
```

See the [SDK README](https://github.com/openstor/openstor-sdk/blob/main/README.md) and [API reference](https://github.com/openstor/openstor-sdk/blob/main/docs/API.md).

## Other clients

- AWS CLI and SDKs using path-style or virtual-host-style endpoints.
- rclone for upload, download, sync, and mount workflows.
- The OpenStor Admin API at `/openstor/admin/v3/...` for administration automation.

Clients must preserve the endpoint host and path when using a proxy or ingress so SigV4 signatures remain valid. When `OPENSTOR_DOMAIN` is configured, use `https://<bucket>.<domain>` for virtual-host style or `https://<endpoint>/<bucket>/<object>` for path style.

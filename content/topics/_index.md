+++
title = "Documentation"
template = "docs.html"
page_template = "docs-page.html"
aliases = ["/docs/", "/docs/topics/"]
[extra]
breadcrumb = "Documentation"
+++

# OpenStor documentation

[OpenStor](https://github.com/openstor/openstor) is the server; [OpenStor CLI and Console](https://github.com/openstor/openstor-cli) provide command-line and browser operations, and [OpenStor SDK](https://github.com/openstor/openstor-sdk) is the Go S3 client. [OpenStor Charts](https://github.com/openstor/charts) deploys the server on Kubernetes, and [OpenStor Migrator](https://github.com/openstor/migrator) converts supported MinIO deployments.

## Get started

- [Docker](/topics/docker/) — run the container image locally or in Compose
- [Configuration](/topics/config/) — environment variables and server options
- [TLS certificates](/topics/tls/) — PEM certificates for S3 and management listeners
- [Kubernetes and Helm](/topics/kubernetes/) — deployment overview
- [Helm chart](/topics/charts/) — install, topology, pools, TLS, upgrades, and expansion
- [Migration from MinIO](/topics/migrator/) — offline whole-cluster conversion to OSXL 1.0
- [CLI & SDK](/topics/cli-sdk/) — command line, console, and Go client

## Deployment and operations

- [Erasure coding](/topics/erasure/), [storage classes](/topics/erasure-storage-class/), [distributed deployment](/topics/distributed/), and [capacity sizing](/topics/distributed-sizing/)
- [Docker Compose](/topics/docker-compose/) and [Docker Swarm](/topics/docker-swarm/)
- [Platform deployment guides](/topics/orchestration/), [kernel tuning](/topics/kernel-tuning/), and [chroot](/topics/chroot/)
- [Compression](/topics/compression/), [metrics](/topics/metrics/), [Prometheus](/topics/prometheus/), [health checks](/topics/healthcheck/), [logging](/topics/logging/), [debugging](/topics/debugging/), and [service limits](/topics/limits/)
- [Veeam integration](/topics/veeam/)

## Identity, encryption and object features

- [Users and IAM](/topics/multi-user/), [administration](/topics/admin/), and [temporary credentials (STS)](/topics/sts/)
- [Server-side encryption](/topics/security/): local SSE-S3 and SSE-C only
- [Bucket notifications](/topics/notifications/) (Webhook only) and [replication](/topics/replication/)
- [Versioning](/topics/versioning/), [lifecycle and ILM](/topics/lifecycle/), [retention](/topics/retention/), and [quota](/topics/quota/)
- [Multi-tenancy](/topics/multi-tenancy/) and [throttling](/topics/throttle/)

## Security and maintenance

- [Private vulnerability reporting and supported versions](https://github.com/openstor/openstor/blob/main/SECURITY.md)
- [Container credentials and non-root storage permissions](https://github.com/openstor/openstor/blob/main/README_DOCKER_SECURITY.md)
- [Maintainer release guide](https://github.com/openstor/openstor/blob/main/docs/releasing.md)

Historical release and review records remain in the server repository under `docs/releases/` and related evidence directories.

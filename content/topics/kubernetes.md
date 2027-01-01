+++
title = "Kubernetes Deployment"
description = "Deploy OpenStor on Kubernetes with the namespaced Helm chart, validate the cluster, and migrate existing MinIO data safely."
+++

OpenStor provides a namespaced Helm chart and no Kubernetes operator. The server keeps its topology in static endpoint arguments and its data layout on the drives, so the chart deploys the server directly without CRDs.

## Deploy

1. Create the root credentials Secret and install the chart as described in the [Helm chart guide](/topics/charts/). The default values deploy four nodes with one drive each.
2. Plan the topology before first start: `server.replicas`, `server.pools`, and `server.drivesPerNode` define the erasure sets. An initialized pool cannot be resized; grow capacity by appending a pool.
3. Configure storage class and drive size in `persistence`; set `tls.enabled` with a wildcard certificate Secret when clients or peers need HTTPS, or enable `tls.certManager` with explicit `dnsNames`. Use `mode: selfSigned` for a chart-managed internal CA, or set `tls.certManager.issuerRef` to an existing internal `Issuer`/`ClusterIssuer`. Public ACME certificates terminate at the external Gateway/Ingress, not on the internal StatefulSet pods. Include every browser-facing S3/Console hostname and the required pod DNS names in the certificate SANs.
4. Expose the client Service through your ingress or load balancer while preserving the `Host` header and request paths for AWS SigV4. Set `server.domain` when you need virtual-host-style `bucket.example.com` access; path-style access continues to work.
5. Optionally enable the embedded Console through the native `--console-address` management listener on the same StatefulSet; do not deploy a separate Console or Dashboard workload or image. Set both `console.publicURL` and the browser-direct S3/STS `console.s3PublicURL`. When replicas × pools is greater than one, expose the management listener with a dedicated Service pinned to pod 0 so browser OIDC transactions and management requests reach one listener consistently.

## Validate

Use [openstor-cli](/topics/cli-sdk/) or any S3-compatible client against the client Service:

```sh
openstor-cli alias set local http://openstor.openstor.svc:9000 openstor "$OPENSTOR_ROOT_PASSWORD"
openstor-cli mb local/check
openstor-cli cp ./sample.bin local/check/
openstor-cli stat local/check/sample.bin
```

For distributed clusters, query `/openstor/health/cluster` and `/openstor/health/cluster/read` to verify write and read quorum before maintenance. In a disposable test cluster, exercise node outages against the set-level read and write thresholds described in the [distributed deployment guide](/topics/distributed/).

## Upgrades and maintenance

The chart defaults to StatefulSet `updateStrategy: OnDelete` because OpenStor requires the same version on all participating nodes and documents no rolling upgrade procedure for distributed deployments. Check quorum, then delete and recreate one pod at a time. Pool expansion is also a planned maintenance restart of all pods.

## Migrating from MinIO

The chart does not ship the migrator. Migrating supported MinIO Erasure deployments is a whole-cluster, offline operation that must finish before OpenStor starts; a per-pod `initContainer` cannot see all drives in a multi-node cluster. Follow the [migration guide](/topics/migrator/) for the supported matrix, fail-closed conversion checks, and Kubernetes Job and offline options.

## Related

- [Helm chart values and operations](/topics/charts/)
- [Migration from MinIO](/topics/migrator/)
- [Distributed deployment](/topics/distributed/)
- [TLS certificates](/topics/tls/)

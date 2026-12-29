+++
title = "Kubernetes Helm Chart"
description = "Install and operate OpenStor on Kubernetes with the namespaced OpenStor Helm chart: topology, server pools, storage, TLS, domain access, upgrades, and migration."
+++

The [OpenStor Charts](https://github.com/openstor/charts) repository provides a namespaced Helm chart for the OpenStor server. It deploys one StatefulSet, one headless Service for stable pod DNS, one client Service, and an optional PodDisruptionBudget. It is not a Kubernetes operator, defines no CRDs, and creates no buckets, users, or policies.

## Prerequisites

- Kubernetes 1.27 or later (the chart sets StatefulSet `persistentVolumeClaimRetentionPolicy`).
- A StorageClass that can provision one PersistentVolume per drive.
- Helm 3 or later.
- A Secret containing the OpenStor root credentials. OpenStor requires every server node and every later restart to use the same saved credentials; the chart never generates or rotates them.

```sh
kubectl create namespace openstor
kubectl -n openstor create secret generic openstor-root \
  --from-literal=OPENSTOR_ROOT_USER=openstor \
  --from-literal=OPENSTOR_ROOT_PASSWORD='change-me'
```

## Install

From the OCI registry:

```sh
helm install openstor oci://ghcr.io/openstor/charts/openstor \
  --namespace openstor \
  --set auth.existingSecret=openstor-root
```

From a checkout of the chart repository:

```sh
helm install openstor ./charts/openstor \
  --namespace openstor \
  --set auth.existingSecret=openstor-root
```

The default values deploy a 4-node distributed Erasure cluster with one drive per node. The container image defaults to `ghcr.io/openstor/openstor` with a tag equal to the chart `appVersion`; pin `image.tag` to a reviewed release tag or digest in production.

## Topology

There is no separate `single` or `distributed` mode switch. The OpenStor server derives the setup type from its endpoint arguments, and the chart renders them from three values:

| Value | Meaning | Default |
| --- | --- | --- |
| `server.replicas` | Pods (nodes) per server pool | `4` |
| `server.pools` | Number of OpenStor server pools | `1` |
| `server.drivesPerNode` | Drives mounted into every pod | `1` |

The StatefulSet runs `server.pools * server.replicas` pods. Pool `i` owns the contiguous pod index range `[i*replicas, (i+1)*replicas-1]`.

- `pools=1, replicas=1, drivesPerNode=1` renders the local path `/data` (single-node FS).
- Any other valid combination renders one endpoint argument per pool:
  `http(s)://<release>-{begin...end}.<release>-headless.<namespace>.svc.<clusterDomain>:9000/data`
  with `/data/{0...N-1}` when `drivesPerNode` is greater than 1.
- Every erasure pool needs a set size between 4 and 16 drives that divides `replicas * drivesPerNode`. The chart fails closed at render time on combinations the server cannot initialize.
- `server.domain` sets `OPENSTOR_DOMAIN` to enable virtual-host-style bucket access. Path-style access continues to work for hosts that do not match a configured domain; see [Domain and virtual-host access](#domain-and-virtual-host-access).

Example, 4 nodes with 4 drives each:

```yaml
server:
  replicas: 4
  pools: 1
  drivesPerNode: 4
persistence:
  size: 2Ti
```

Example, two pools of 4 nodes with 2 drives each:

```yaml
server:
  replicas: 4
  pools: 2
  drivesPerNode: 2
persistence:
  size: 1Ti
```

## Server pools and capacity expansion

A server pool is an OpenStor server concept, not a Kubernetes availability zone. An initialized pool records its endpoint count, order, and drive layout on the drives. **Never change `server.replicas` or `server.drivesPerNode` for an existing pool.** Changing them alters the erasure set layout and existing objects cannot locate their shards.

To add capacity, append a new pool while keeping every existing pool's values unchanged, then restart all pods so every node receives the complete ordered endpoint list:

```yaml
server:
  replicas: 4
  pools: 2        # pool 0: pods 0..3, pool 1: pods 4..7
  drivesPerNode: 4
```

New objects are placed by available space across pools; existing objects are not moved and the redundancy of existing objects does not change. The restart is a planned maintenance operation; the chart does not claim zero downtime. Because one StatefulSet backs all pools, every pool in a release shares the same `storageClass`, volume size, `drivesPerNode`, and pod template. Pools with different drive specifications are not supported by this chart.

## Storage and data safety

- Persistent drives use `volumeClaimTemplates` named `data-0` through `data-N-1`, one PVC per drive per pod.
- `persistentVolumeClaimRetentionPolicy` is `Retain` for both deletion and scale-down, so `helm uninstall` leaves the data volumes in place.
- `persistence.enabled: false` uses `emptyDir` and is only suitable for disposable test deployments; data is lost when a pod is removed.
- Drive `i` is mounted at `persistence.mountPath` when `drivesPerNode` is 1, otherwise at `<mountPath>/<i>`.
- Prepare dedicated, empty drives for a new deployment and reuse the existing directories when restarting that deployment. Multiple directories on one disk share a failure domain.

## TLS

```yaml
tls:
  enabled: true
  existingSecret: openstor-tls   # keys: public.crt and private.key (optional CAs/)
```

The Secret is mounted read-only at `/etc/openstor/certs` and the server is started with `--certs-dir /etc/openstor/certs`. Endpoint arguments and probes switch to HTTPS automatically.

Every pod needs a certificate valid for its pod DNS name, typically a wildcard certificate for the release headless Service domain. For external virtual-host access, the client-facing certificate must cover the bucket hostnames (usually `*.example.com`); a wildcard certificate does not cover multi-label bucket names such as `a.b.example.com`.

OpenStor server has no native ACME/autocert implementation and consumes certificate files from `--certs-dir` only (`public.crt`, `private.key`, optional `CAs/`). The chart therefore supports optional cert-manager integration to issue and rotate certificates.

### cert-manager

cert-manager integration is disabled by default, requires cert-manager CRDs in the cluster and `tls.enabled: true`, and is mutually exclusive with `tls.existingSecret`. The chart stays namespaced and creates only namespaced `Issuer` and `Certificate` resources; use `tls.certManager.issuerRef` to reference an existing `Issuer` or `ClusterIssuer`.

cert-manager writes `tls.crt`, `tls.key`, and optionally `ca.crt`. The chart projects `tls.crt` to `public.crt`, `tls.key` to `private.key`, and mounts `ca.crt` (when present) under `/etc/openstor/certs/CAs`. The existing `tls.existingSecret` path is unchanged.

Self-signed with a chart-managed CA:

```yaml
tls:
  enabled: true
  certManager:
    enabled: true
    mode: selfSigned
    certificate:
      dnsNames:
        - openstor-openstor.openstor.svc.cluster.local
        - openstor-openstor-headless.openstor.svc.cluster.local
        - "*.openstor-openstor-headless.openstor.svc.cluster.local"
```

This mode creates a `SelfSigned` Issuer, a CA `Certificate`/Secret, a CA `Issuer`, and the server `Certificate`. `ca.crt` is mounted into `CAs/` for peer trust; direct clients must trust `ca.crt` from the server Secret or the CA Secret (default `<release>-openstor-ca`).

ACME with a DNS-01 wildcard solver:

```yaml
tls:
  enabled: true
  certManager:
    enabled: true
    mode: acme
    acme:
      email: ops@example.com
      server: https://acme-v02.api.letsencrypt.org/directory
      privateKeySecretRef: openstor-acme-account-key
      solvers:
        - dns01:
            cloudDNS:
              project: my-project
              serviceAccountSecretRef:
                name: clouddns-service-account
                key: service-account.json
    certificate:
      dnsNames:
        - s3.example.com
        - "*.s3.example.com"
        - "*.openstor-headless.openstor.svc.cluster.local"
```

Wildcard and per-pod/headless DNS SANs require DNS-01; HTTP-01 cannot issue wildcard certificates. List the exact per-pod or headless names you need explicitly. Public ACME CAs such as Let's Encrypt cannot validate cluster-local `.svc.cluster.local` names, so use `selfSigned` for internal distributed peer certificates unless your ACME endpoint and DNS can validate those names (for example split-horizon DNS). HTTP-01 is only usable for non-wildcard, externally reachable names.

To use an existing issuer, for example an externally managed `ClusterIssuer`, set `issuerRef` and omit `acme.email`; the chart renders only the server `Certificate`:

```yaml
tls:
  enabled: true
  certManager:
    enabled: true
    mode: acme
    issuerRef:
      name: letsencrypt-dns01
      kind: ClusterIssuer
    certificate:
      dnsNames:
        - s3.example.com
        - "*.s3.example.com"
```

The chart fails closed on invalid combinations: cert-manager without `tls.enabled`, `tls.existingSecret` combined with cert-manager, an invalid mode, empty `dnsNames`, missing ACME `email` when creating an issuer, or disabled issuer creation without an `issuerRef.name`.

The OpenStor Dashboard is deployed separately and is not part of this chart. It can consume the same certificate Secret or CA if desired through its own `--tls-cert`, `--tls-key`, `--s3-ca`, and `--admin-ca` flags.

## Access and services

- **Client Service:** `<release>-openstor` inside the namespace, type `service.type` (default `ClusterIP`), port `service.port` (default `9000`).
- **Headless Service:** `<release>-openstor-headless` with `publishNotReadyAddresses: true` so peers resolve each other before readiness.
- **Health endpoints:** `/openstor/health/live` (startup and liveness) and `/openstor/health/ready` (readiness) report process health only. Use `/openstor/health/cluster` and `/openstor/health/cluster/read` for distributed write and read quorum checks before maintenance.
- **Ingress or load balancer:** preserve the original `Host` header and do not rewrite paths or request bodies, so AWS SigV4 signatures remain valid. Terminate TLS correctly or pass it through.

### Domain and virtual-host access

Setting `server.domain` (for example `example.com`) configures `OPENSTOR_DOMAIN`. With a domain configured, OpenStor accepts both styles:

- `Host: bucket.example.com`, `GET /object` uses virtual-host style: bucket from the Host prefix, object from the path.
- Requests whose Host does not match `.<domain>` (for example the cluster Service name or a load balancer address) continue to use path-style `Host/bucket/object`.

Multiple comma-separated domains are accepted, but overlapping suffixes are rejected at startup. Virtual-host access still requires wildcard DNS for `*.example.com` pointing at your ingress or load balancer and a matching certificate; the chart does not create DNS records or Ingress resources.

## Values reference

| Value | Description | Default |
| --- | --- | --- |
| `image.repository` | Server image repository | `ghcr.io/openstor/openstor` |
| `image.tag` | Image tag; defaults to chart `appVersion` | `""` |
| `image.pullPolicy` | Image pull policy | `IfNotPresent` |
| `imagePullSecrets` | Image pull secrets | `[]` |
| `auth.existingSecret` | **Required** Secret with `OPENSTOR_ROOT_USER` and `OPENSTOR_ROOT_PASSWORD` | `""` |
| `server.replicas` | Pods per pool | `4` |
| `server.pools` | Number of server pools | `1` |
| `server.drivesPerNode` | Drives per pod | `1` |
| `server.port` | S3 listen port | `9000` |
| `server.domain` | Optional `OPENSTOR_DOMAIN` value | `""` |
| `server.extraArgs` | Extra server flags placed before endpoints | `[]` |
| `server.extraEnv` | Extra container environment entries | `[]` |
| `persistence.enabled` | Use PVCs instead of `emptyDir` | `true` |
| `persistence.storageClass` | StorageClass for the drive PVCs | `""` |
| `persistence.accessModes` | PVC access modes | `["ReadWriteOnce"]` |
| `persistence.size` | Size of each drive PVC | `100Gi` |
| `persistence.mountPath` | Drive mount base path | `/data` |
| `tls.enabled` | Enable TLS | `false` |
| `tls.existingSecret` | Secret with `public.crt` and `private.key` | `""` |
| `tls.certManager.enabled` | Issue/manage the TLS Secret with cert-manager (requires `tls.enabled`) | `false` |
| `tls.certManager.mode` | `selfSigned` (chart CA) or `acme` | `selfSigned` |
| `tls.certManager.certificate.dnsNames` | Explicit DNS SANs for the server certificate | `[]` |
| `tls.certManager.issuerRef.name` | Reference an existing `Issuer`/`ClusterIssuer` instead of creating one | `""` |
| `tls.certManager.acme.email` | ACME account email when creating an ACME issuer | `""` |
| `tls.certManager.acme.server` | ACME directory URL | Let's Encrypt production |
| `tls.certManager.acme.privateKeySecretRef` | ACME account key Secret name | `<fullname>-acme-account-key` |
| `tls.certManager.acme.solvers` | cert-manager ACME solver list (for example DNS-01) | `[]` |
| `service.type` | Client Service type | `ClusterIP` |
| `service.port` | Client Service port | `9000` |
| `service.annotations` | Client Service annotations | `{}` |
| `podDisruptionBudget.enabled` | Render a PodDisruptionBudget | `false` |
| `podDisruptionBudget.maxUnavailable` | PDB maxUnavailable | `1` |
| `updateStrategy.type` | StatefulSet update strategy | `OnDelete` |
| `affinity` | Pod affinity; defaults to soft hostname anti-affinity | `{}` |
| `topologySpreadConstraints` | Pod topology spread constraints | `[]` |
| `nodeSelector`, `tolerations` | Scheduling constraints | `{}` / `[]` |
| `resources`, `securityContext`, `podSecurityContext` | Container and pod security/resources | `{}` |
| `podAnnotations`, `podLabels` | Extra pod metadata | `{}` |
| `terminationGracePeriodSeconds` | Pod termination grace period | `30` |
| `clusterDomain` | Cluster DNS domain used in endpoints | `cluster.local` |
| `nameOverride`, `fullnameOverride` | Name overrides | `""` |

## Upgrades and maintenance

`updateStrategy.type` defaults to `OnDelete`. OpenStor requires the same version on all participating nodes and does not document a rolling upgrade procedure for distributed deployments. Treat version changes and pool expansions as planned maintenance:

1. Check `/openstor/health/cluster` and `/openstor/health/cluster/read` to confirm quorum.
2. Delete and recreate pods one at a time, or drain one node at a time, keeping enough drives in every erasure set healthy for writes.
3. Set `updateStrategy.type=RollingUpdate` only after verifying that your topology and parity tolerate the rollout.

The same rule applies to root credentials: do not rotate the Secret as part of an upgrade. All nodes must keep using the saved credentials stored on the drives.

## Migrating existing MinIO data on Kubernetes

The Helm chart deploys only the server; it does not run the [OpenStor Migrator](/topics/migrator/). Migration is a whole-cluster, offline operation that must finish before OpenStor starts on the converted drives.

A per-pod `initContainer` cannot perform a multi-node conversion: the migrator requires all four source drives to be visible in one process for whole-cluster preflight and transaction commit, while each pod in a multi-node deployment mounts only its own drives. For node-local PersistentVolumes that cannot be attached to one node, run the migrator offline with the drives attached to a migration host. If all source PVCs can be mounted into one pod, run a dedicated one-shot Job before installing or after scaling the server to zero, following the [migration guide](/topics/migrator/).

The migrator refuses to convert any drive that already contains `.openstor.sys`, so already-converted OpenStor data cannot be converted a second time.

## Limitations

- No operator or CRDs; lifecycle is Helm plus manual maintenance.
- No bucket, user, policy, or replication jobs in the chart; manage them with S3 and Admin APIs or `openstor-cli`.
- All pools in one release share the same drive specification.
- Lifecycle tier transitions are currently unavailable in distributed and multi-pool deployments; the current durable ILM target protocol supports only native, single-pool, local erasure storage.

+++
title = "Kubernetes Helm Chart"
description = "Install and operate OpenStor on Kubernetes with the namespaced OpenStor Helm chart: topology, server pools, storage, TLS, domain access, upgrades, and migration."
+++

The [OpenStor Charts](https://github.com/openstor/charts) repository provides a namespaced Helm chart for the OpenStor server. It deploys one StatefulSet, one headless Service for stable pod DNS, one S3 client Service, and optional Console Service, Ingress, and PodDisruptionBudget. The optional Admin + Console management listener runs in the same server container; there is no standalone browser application or bootstrap job. It is not a Kubernetes operator, defines no CRDs, and creates no buckets, users, or policies.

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

OpenStor server has no native ACME/autocert implementation and consumes certificate files from `--certs-dir` only (`public.crt`, `private.key`, optional `CAs/`). The chart therefore supports optional cert-manager integration to issue and rotate certificates. `selfSigned` is the only chart-managed mode; public ACME certificates terminate at the external Gateway/Ingress, not on internal StatefulSet pods.

### cert-manager

cert-manager integration is disabled by default, requires cert-manager CRDs in the cluster and `tls.enabled: true`, and is mutually exclusive with `tls.existingSecret`. The chart stays namespaced and creates only namespaced `Issuer` and `Certificate` resources. To reference an existing `Issuer` or `ClusterIssuer`, set `tls.certManager.issuerRef.name` and `tls.certManager.issuerRef.kind`; the chart then renders only the server `Certificate`. Include the Console Service or direct public DNS name in `dnsNames` when the Console uses this certificate.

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
        - openstor-openstor-console.openstor.svc.cluster.local
        - openstor-openstor-headless.openstor.svc.cluster.local
        - "*.openstor-openstor-headless.openstor.svc.cluster.local"
```

This mode creates a `SelfSigned` Issuer, a CA `Certificate`/Secret, a CA `Issuer`, and the server `Certificate`. `ca.crt` is mounted into `CAs/` for peer trust; direct clients must trust `ca.crt` from the server Secret or the CA Secret (default `<release>-openstor-ca`).

To use an existing internal issuer, set `issuerRef` with `mode: selfSigned`; the chart renders only the server `Certificate`:

```yaml
tls:
  enabled: true
  certManager:
    enabled: true
    mode: selfSigned
    issuerRef:
      name: internal-ca
      kind: ClusterIssuer
    certificate:
      dnsNames:
        - openstor-openstor.openstor.svc.cluster.local
        - openstor-openstor-console.openstor.svc.cluster.local
        - "*.openstor-openstor-headless.openstor.svc.cluster.local"
```

The chart fails closed when `tls.enabled` is false with cert-manager enabled, when `tls.existingSecret` and cert-manager are both set, when the mode is not `selfSigned`, when `dnsNames` is empty, or when self-signed issuer creation is disabled without an `issuerRef.name`.

## Admin and Console

Set `console.enabled=true` to add `--console-address :9001` to the OpenStor container. This one native management listener serves the Admin API and the embedded [OpenStor Console](/topics/dashboard/) UI/API; the S3 listener and S3 Service serve neither. Root, enabled native IAM users, and OIDC users sign in with their normal server-side permissions. No IAM bootstrap job is needed.

The chart creates `<fullname>-console` and consistently selects only `statefulset.kubernetes.io/pod-name: <fullname>-0`, including single-pod deployments. This gives distributed deployments one deterministic management endpoint. OIDC transactions and node-local management tasks require this fixed endpoint. Ingress session affinity does not create distributed session state and must not be used as a substitute for the pod-0 Service.

Both `console.publicURL` and `console.s3PublicURL` are required whenever the Console is enabled. `publicURL` is the stable browser origin for the Admin API and Console. `s3PublicURL` is the stable browser-direct S3/STS origin and is also used for presigned sharing links. Browsers must be able to reach both origins directly; do not let the server derive them from wildcard listener addresses or pod IPs.

### Direct TLS with stable browser origins

For direct HTTPS, enable `tls` with an existing certificate Secret or the internal self-signed CA. The same mounted certificate directory is passed through `--console-certs-dir`. The certificate SANs must cover both browser-facing hostnames as well as the S3, Console, and pod DNS names. This complete example uses a chart-managed internal CA:

```yaml
auth:
  existingSecret: openstor-root
console:
  enabled: true
  publicURL: https://console.example.com
  s3PublicURL: https://s3.example.com
tls:
  enabled: true
  certManager:
    enabled: true
    mode: selfSigned
    certificate:
      dnsNames:
        - console.example.com
        - s3.example.com
        - openstor-openstor.openstor.svc.cluster.local
        - openstor-openstor-console.openstor.svc.cluster.local
        - openstor-openstor-headless.openstor.svc.cluster.local
        - "*.openstor-openstor-headless.openstor.svc.cluster.local"
```

Route `console.example.com` directly to the Console Service and `s3.example.com` directly to the S3 Service. Browsers must trust the internal CA. If you use `tls.existingSecret` instead, its certificate must contain the same matching SANs.

### Public TLS termination at a Gateway/Ingress

For public TLS termination at a Gateway/Ingress, leave the internal Console cleartext only when all trusted proxy source addresses are explicit. The S3/STS origin must still be exposed directly to browsers with a certificate matching `s3PublicURL`:

```yaml
console:
  enabled: true
  publicURL: https://console.example.com
  s3PublicURL: https://s3.example.com
  trustedProxies:
    - 10.0.0.0/8
    - fd00::/8
  ingress:
    enabled: true
    className: nginx
    hosts:
      - host: console.example.com
        paths:
          - path: /
            pathType: Prefix
    tls:
      - secretName: console-public-tls
        hosts:
          - console.example.com
```

`publicURL` sets `OPENSTOR_CONSOLE_PUBLIC_URL`, `s3PublicURL` sets `OPENSTOR_CONSOLE_S3_PUBLIC_URL` for browser-direct S3/STS requests and presigned sharing, and `trustedProxies` sets `OPENSTOR_CONSOLE_TRUSTED_PROXIES`. `sessionDuration` sets `OPENSTOR_CONSOLE_SESSION_DURATION` (default `3600` seconds, allowed range `900`–`43200`), and `maxSessionsPerParent` sets `OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT` (default `64`, allowed range `1`–`1024`). The proxy must send exactly one `X-Forwarded-Proto: https` and preserve the configured public host (or send one matching `X-Forwarded-Host`). A cleartext non-loopback Console fails closed without both trusted proxies and an HTTPS public URL. Use non-default root credentials before any non-loopback exposure. `console.service` controls the dedicated Service type, port, and annotations; `console.ingress` optionally renders an Ingress targeting that pod-0 Service. The management listener is independent of the S3 port and has no S3 CORS middleware or `/crossdomain.xml`.

## Access and services

- **Client Service:** `<release>-openstor` inside the namespace, type `service.type` (default `ClusterIP`), port `service.port` (default `9000`).
- **Headless Service:** `<release>-openstor-headless` with `publishNotReadyAddresses: true` so peers resolve each other before readiness.
- **Health endpoints:** `/openstor/health/live` (startup and liveness) and `/openstor/health/ready` (readiness) report process health only. Use `/openstor/health/cluster` and `/openstor/health/cluster/read` for distributed write and read quorum checks before maintenance.
- **Ingress or load balancer:** preserve the original `Host` header and do not rewrite paths or request bodies, so AWS SigV4 signatures remain valid. Terminate TLS correctly or pass it through.

### Domain and virtual-host access

Setting `server.domain` (for example `example.com`) configures `OPENSTOR_DOMAIN`. With a domain configured, OpenStor accepts both styles:

- `Host: bucket.example.com`, `GET /object` uses virtual-host style: bucket from the Host prefix, object from the path.
- Requests whose Host does not match `.<domain>` (for example the cluster Service name or a load balancer address) continue to use path-style `Host/bucket/object`.

Multiple comma-separated domains are accepted, but overlapping suffixes are rejected at startup. Virtual-host access still requires wildcard DNS for `*.example.com` pointing at your ingress or load balancer and a matching certificate; the chart does not create DNS records or an S3 Ingress (the optional `console.ingress` only publishes the Console Service).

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
| `console.enabled` | Enable the native Admin + Console management listener | `false` |
| `console.port` | Management listener port | `9001` |
| `console.publicURL` | **Required when enabled** stable HTTPS (`https://`) browser Console/Admin origin (`OPENSTOR_CONSOLE_PUBLIC_URL`) | `""` |
| `console.s3PublicURL` | **Required when enabled** HTTPS (`https://`) browser-direct S3/STS origin, also used for presigned links (`OPENSTOR_CONSOLE_S3_PUBLIC_URL`) | `""` |
| `console.trustedProxies` | Literal trusted proxy IPs/CIDRs (`OPENSTOR_CONSOLE_TRUSTED_PROXIES`) | `[]` |
| `console.sessionDuration` | Default session lifetime in seconds (`900`–`43200`) | `3600` |
| `console.maxSessionsPerParent` | Max active temporary credentials per parent (`1`–`1024`) | `64` |
| `console.service.type` | Dedicated pod-0 Console Service type | `ClusterIP` |
| `console.service.port` | Dedicated pod-0 Console Service port | `9001` |
| `console.service.annotations` | Console Service annotations | `{}` |
| `console.ingress.enabled` | Render an Ingress targeting the pod-0 Console Service | `false` |
| `console.ingress.className` | Ingress class name | `""` |
| `console.ingress.annotations` | Ingress annotations | `{}` |
| `console.ingress.hosts` | Non-empty host/path rules required when Ingress is enabled | `[]` |
| `console.ingress.tls` | Ingress TLS entries | `[]` |
| `persistence.enabled` | Use PVCs instead of `emptyDir` | `true` |
| `persistence.storageClass` | StorageClass for the drive PVCs | `""` |
| `persistence.accessModes` | PVC access modes | `["ReadWriteOnce"]` |
| `persistence.size` | Size of each drive PVC | `100Gi` |
| `persistence.mountPath` | Drive mount base path | `/data` |
| `tls.enabled` | Enable TLS | `false` |
| `tls.existingSecret` | Secret with `public.crt` and `private.key` | `""` |
| `tls.certManager.enabled` | Issue/manage the TLS Secret with cert-manager (requires `tls.enabled`) | `false` |
| `tls.certManager.mode` | Chart-managed certificate mode; `selfSigned` only | `selfSigned` |
| `tls.certManager.certificate.name`, `tls.certManager.certificate.secretName` | Server `Certificate` and Secret names (default `<fullname>-tls`) | `""` |
| `tls.certManager.certificate.dnsNames` | Explicit DNS SANs for the server/Console certificate | `[]` |
| `tls.certManager.certificate.ipAddresses`, `tls.certManager.certificate.commonName` | Optional IP SANs and Common Name for the server certificate | `[]` / `""` |
| `tls.certManager.certificate.duration` | Server certificate duration | `2160h` |
| `tls.certManager.certificate.renewBefore` | Server certificate renewal window | `360h` |
| `tls.certManager.certificate.privateKey`, `tls.certManager.certificate.secretTemplate` | Optional cert-manager `privateKey` and `secretTemplate` pass-through | `{}` |
| `tls.certManager.issuerRef.name` | Reference an existing `Issuer`/`ClusterIssuer` instead of creating one | `""` |
| `tls.certManager.issuerRef.kind` | Referenced issuer kind (`Issuer` or `ClusterIssuer`) | `Issuer` |
| `tls.certManager.issuerRef.group` | Referenced issuer API group | `cert-manager.io` |
| `tls.certManager.selfSigned.createIssuer` | Create the chart-managed `SelfSigned` CA issuer chain | `true` |
| `tls.certManager.selfSigned.issuerName`, `tls.certManager.selfSigned.caIssuerName` | Optional custom names for the self-signed and CA `Issuer` resources | `""` |
| `tls.certManager.selfSigned.ca.name`, `secretName`, `commonName` | Optional CA `Certificate`/Secret/CN overrides | `""` |
| `tls.certManager.selfSigned.ca.duration` | Self-signed CA certificate duration | `87600h` |
| `tls.certManager.selfSigned.ca.renewBefore`, `privateKey` | Optional CA renewal window and `privateKey` pass-through | `""` / `{}` |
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

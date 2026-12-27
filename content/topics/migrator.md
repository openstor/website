+++
title = "Migration from MinIO"
description = "Convert supported offline MinIO Erasure XL deployments to OpenStor OSXL 1.0 with the standalone OpenStor Migrator: supported matrix, safety invariants, CLI workflow, and Kubernetes notes."
+++

OpenStor Migrator is a standalone, GNU AGPL-3.0 migration tool in the [openstor/migrator](https://github.com/openstor/migrator) repository. It converts supported MinIO deployments and their on-disk metadata into OpenStor's native **OSXL 1.0** format. It is a separate repository from the Apache-2.0 OpenStor server; its production/root module shares only the public Apache-2.0 `pkg/osxl`, `pkg/migration`, `pkg/s3/checksum`, and `pkg/bucket/object/lock` packages. The nested test driver module has test-only MinIO/provenance dependencies, and `Dockerfile.test` builds the pinned MinIO source for E2E; neither is a production runtime dependency of the migrator binary.

Migration is a **source-preserving, whole-cluster, offline** operation. A conversion validates the complete supported source topology and metadata before its first write, rejects unsupported states explicitly, and never leaves a partially converted deployment silently bootable.

## Supported source matrix

The initial supported matrix is intentionally narrow; anything outside it is rejected with a blocking report.

| Dimension | Supported value |
| --- | --- |
| Source repository | `https://github.com/minio/minio` at the pinned commit in the migrator repository |
| Backend | Erasure XL, `format.json` `format: "xl"`, `xl.version: "3"` |
| Topology | 4 nodes, 1 drive per node, 1 server pool, 1 erasure set, 4 drives |
| Object metadata | XL2 header major 1 minor 3, indexed metadata version 3 |
| Availability | Cleanly stopped, offline, read-only-consistent; all four drives present |
| Target | OpenStor OSXL 1.0 through the target-owned `pkg/osxl` and `pkg/migration` contracts, with target metadata validated by `pkg/s3/checksum` and `pkg/bucket/object/lock` |

Out of scope and rejected: live or online migration, rolling mixed-version operation, FS, gateway, NAS, `xl-single`, older XL2 or JSON metadata, external KMS, SSE-KMS, LDAP, etcd/CoreDNS/federation, OPA, non-Webhook notifications, replication/ILM remote targets, and transitioned or free-version objects.

Supported source features include unversioned, versioning-enabled, and versioning-suspended buckets; null, multiple, and delete-marker versions; inline and external erasure objects; completed multipart objects; user metadata, tags, object lock/retention/legal-hold metadata; supported compression layouts; SSE-C and local SSE-S3; bucket metadata (versioning, object lock, policy, lifecycle without transitions, tagging, quota, AES256 encryption, Webhook notifications); native IAM users, groups, policies, mappings, and service accounts; and the supported server configuration subsystems. See the [migrator specification](https://github.com/openstor/migrator/blob/main/docs/specs/2026-12-25-openstor-migrator-spec.md) for the exact list and every rejection rule.

## Modern S3 metadata conversion behavior

The migrator validates modern object-state metadata with the public Apache-2.0
OpenStor target codecs (`pkg/s3/checksum` and `pkg/bucket/object/lock`) and
preserves it byte-for-byte only when the entire state is valid and internally
consistent. `migration.TargetFormatVersion` remains `1`; no OSXL format change
or new storage format is introduced.

### Accepted versioned source state keys

These exact MinIO-namespaced keys (case-insensitive key match; canonical target
spelling below) map to the OpenStor internal keys only when their values pass
the stated validation:

| Source MinIO key | Target OpenStor key | Validation required before preservation |
| --- | --- | --- |
| `x-minio-internal-s3-checksum-v1` | `X-OpenStor-Internal-S3-Checksum-V1` | Strict V1 checksum metadata; supported algorithm/type matrix; valid base64 digest; composite digest has positive part count and CRC64NVME never uses `COMPOSITE` |
| `x-minio-internal-s3-part-checksums-v1` | `X-OpenStor-Internal-S3-Part-Checksums-V1` | Strict V1 part state; non-empty consecutive parts starting at 1; valid sizes/digests; requires checksum metadata; sizes total target logical object size; finalized digest/algorithm/type match checksum metadata; state must match the converted physical part layout: unmarked state matches physical part numbers and logical per-part sizes, while marker-compacted state matches multi-part physical layout exactly or is physical part 1 covering the whole logical object size |
| `x-minio-internal-s3-upload-identity-v1` | `X-OpenStor-Internal-S3-Upload-Identity-V1` | Strict V1 upload identity; `completed` is true; bucket/object match the converted object; version/null state matches the converted object version; a zero-version object requires the empty unversioned form for an unversioned bucket and the literal `null` form for a versioning-enabled or suspended bucket |
| `x-minio-internal-s3-logical-parts-v1` | `X-OpenStor-Internal-S3-Logical-Parts-V1` | Canonical base64 SHA-256 marker equal to the logical-part marker of the exact raw part-state value; requires part state; multi-part state requires matching completed upload identity |
| `x-minio-internal-s3-event-hold-v1` | `X-OpenStor-Internal-s3-event-hold-v1` | Strict event-hold state JSON; valid `GOVERNANCE`/`COMPLIANCE` mode, `ON`/`OFF` state, and bounded single-unit duration; `ON` requires duration; `OFF` requires nonzero high-water and release times; the converted bucket must have Object Lock enabled from its converted object-lock configuration |

Delete markers cannot carry any of these state keys. The migrator rejects
partial, conflicting, unknown-field, wrong-version, mismatched-identity, bad
marker-hash, invalid algorithm/type/digest, part-state physical layout mismatch,
marker-shape mismatch, zero-version identity/versioning mismatch, or event-hold
state on a bucket without Object Lock enabled before any write; it never drops
a field to make conversion succeed.

Logical object size follows the target `crypto.GetActualSize` rules: compressed
objects use internal `actual-size`, encrypted non-compressed objects use
decrypted size, and legacy plaintext objects fall back to part size when actual
sizes are absent. Part-state totals and per-part sizes must remain coherent with
that layout; malformed compressed or encrypted layouts are rejected before
writes.

### Explicitly rejected source metadata

- **MinIO internal `crc` is never an S3 logical checksum.** The key
  `x-minio-internal-crc` is opaque/bitrot-related metadata. The migrator rejects
  it explicitly and never maps it to `X-OpenStor-Internal-S3-Checksum-V1` or any
  other logical-checksum key, and does not silently drop it. A source object
  containing it blocks conversion with exit code `2`.
- **Active multipart state remains blocked.** `.minio.sys/multipart` state is
  rejected, and `x-minio-multipart-checksum` /
  `x-minio-multipart-checksum-type` in user metadata are rejected as active
  multipart checksum markers.
- **Unknown or reserved keys fail closed.** Unknown `x-minio-internal-*` keys,
  transition/tier/free-version state, source keys already using
  `X-OpenStor-Internal-` / `x-openstor-internal-`, SSE-KMS metadata, and
  invalid event-hold forms are rejected before the first write.
- **Target contract pin:** the migrator module pins
  `github.com/openstor/openstor v0.0.0-20261227040235-d435b92230d6` (commit
  `d435b92230d6`) for the public `pkg/osxl`, `pkg/migration`,
  `pkg/s3/checksum`, and `pkg/bucket/object/lock` validation packages. That
  target commit is currently unpublished and may not be resolvable from public
  Go module proxies; resolving or building against it requires access to the
  pinned OpenStor source/workspace cache until it is published. No OpenStor
  `internal/` package is imported and no AGPL code is moved into Apache-2.0
  repositories.

### Verification boundary and not-verified real-source scenarios

The pinned real MinIO source does not emit the exact versioned `s3-*-v1` source
keys above. Accepted mappings are therefore verified with synthetic conversion
fixtures and target public-codec round trips, plus unit/race tests; the
historical four-node real-source E2E passed on the earlier OpenStor
`5de4f9c738e9aeebd5cf670776e6bcaf2d8a855c` target before these modern state
mappings existed. **Not verified:** real-source MinIO E2E with a modern source
object carrying `x-minio-internal-crc` (expected rejection) or the exact
versioned checksum/upload-identity/logical-parts/event-hold keys, and real
OpenStor `d435b92230d6` target readback after migrating those states. Those
real-source scenarios are not verified and require a new E2E run; unit and
round-trip evidence must not be reported as real-source verification. See the
[migrator status](https://github.com/openstor/migrator/blob/main/docs/status.md)
for the current evidence record.

## Safety invariants

1. **Fail closed.** Unknown formats, versions, fields, metadata keys, encryption or compression schemes, topology states, and authorization semantics are rejected before the first write.
2. **Already-converted guard.** Any source root containing `.openstor.sys` is refused with `source root ... already contains .openstor.sys`. A mix of converted and unconverted drives is also rejected. Already-converted OpenStor data can never be converted a second time.
3. **Whole-cluster preflight.** A missing, duplicate, mixed, or inconsistent drive fails the entire run. There is no partial migration of one drive, bucket, or object version.
4. **Source preservation.** Conversion requires a mandatory `--backup-dir` for source-preserving backups and keeps source data byte-for-byte unchanged until the durable commit intent.
5. **Transactional commit.** A durable prepare/validate/commit journal in `--state-dir` spans every drive and system-metadata root. Staging, recovery, and rollback are explicit; rollback is refused after `COMMIT_INTENT` or after any target process may have booted or mutated data.
6. **Semantic equivalence.** Version IDs, delete markers, inline payloads, erasure layout, bitrot descriptors, encryption state, policy, and target references are preserved exactly or the conversion is rejected.
7. **No silent downgrade.** Unsupported local SSE, remote-tier, transition, or policy states never fall back to plaintext, dropped fields, or weaker authorization.

## Build

Build the binary from source with the Go toolchain required by `go.mod`:

```sh
git clone https://github.com/openstor/migrator
cd migrator
go build -o migrator .
./migrator --help
```

Multi-architecture container images (`linux/amd64`, `linux/arm64`) are published to `ghcr.io/openstor/migrator` and, when Docker Hub credentials are configured, `openstor/migrator`. Canary builds use `:canary` and `:sha-<short>`; release images use immutable `RELEASE.YYYY-MM-DDTHH-MM-SSZ` tags, and `latest` is promoted separately by digest after publication. Use a reviewed release tag, not `:canary`, for migration work:

```sh
docker run --rm ghcr.io/openstor/migrator:<reviewed-tag> --version
```

Mount the four offline source drive roots plus the state and backup directories into the container, and provide secret values through environment variables. The release gates in the [migrator status](https://github.com/openstor/migrator/blob/main/docs/status.md) still apply before any production-use claim.

## Requirements

- All four source drive roots must be local directories visible to the same migrator process. The tool does not migrate one drive at a time.
- The source deployment must be stopped and quiescent, with all four drives present.
- `--state-dir` and `--backup-dir` are required for `convert`. Both must be dedicated directories outside every source root. `convert` requires an empty state directory and an empty backup directory at the start, creates them with mode `0700` if missing, and rejects paths inside a source root. Size the backup directory for a source-preserving copy of the deployment.
- Optional master key for local SSE-S3, source root credentials, and target root credentials. Credential values use the form `ACCESS_KEY:SECRET_KEY`.
- Secret files must be regular non-symlink files with no group or other permissions (mode `0600`). Environment alternatives are:
  - `OPENSTOR_MIGRATOR_MASTER_KEY`
  - `OPENSTOR_MIGRATOR_SOURCE_CREDENTIALS`
  - `OPENSTOR_MIGRATOR_TARGET_ROOT_CREDENTIALS`

Environment variables are the practical choice in Kubernetes: kubelet mounts Secret volumes as symlinks, which the migrator's secret-file validation rejects.

## Workflow

Stop every MinIO node before conversion, then run the commands from the migration host.

1. **Preflight:**

```sh
./migrator check \
  --source-root /mnt/src/disk1 \
  --source-root /mnt/src/disk2 \
  --source-root /mnt/src/disk3 \
  --source-root /mnt/src/disk4 \
  --master-key-file /secure/master.key \
  --source-credentials-file /secure/source.creds \
  --target-root-credentials-file /secure/target.creds
```

`check` prints `OK deployment=... drives=4 objects=... system_documents=...` or exits non-zero with `BLOCKED: <reason>`. It performs no writes.

2. **Convert:**

```sh
./migrator convert \
  --source-root /mnt/src/disk1 \
  --source-root /mnt/src/disk2 \
  --source-root /mnt/src/disk3 \
  --source-root /mnt/src/disk4 \
  --state-dir /secure/migrator-state \
  --backup-dir /secure/migrator-backup \
  --master-key-file /secure/master.key \
  --source-credentials-file /secure/source.creds \
  --target-root-credentials-file /secure/target.creds
```

On success it prints `COMMITTED txn=... deployment=... objects=... system_documents=...`.

3. **Verify:**

```sh
./migrator verify --state-dir /secure/migrator-state
```

4. **Start OpenStor** on the same four endpoints, topology, and root credentials, then read back buckets, objects, versions, IAM, and configuration with `openstor-cli` or the [OpenStor SDK](/topics/cli-sdk/).

### Interrupted or failed conversion

Inspect the journal state and recover explicitly:

```sh
./migrator recover --state-dir /secure/migrator-state
./migrator recover --state-dir /secure/migrator-state --commit
./migrator rollback --state-dir /secure/migrator-state
```

- `recover` reports the journal state; `recover --commit` rolls a fully staged transaction forward.
- `rollback` reverts an uncommitted transaction from the source-preserving backup. It is refused after `COMMIT_INTENT`.
- Never start OpenStor against a partially converted deployment. Fix or recover the migration first.

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Command succeeded |
| `1` | Usage or flag error |
| `2` | Preflight blocked or conversion failed |
| `3` | Integrity violation, or rollback refused |
| `4` | Verification, recovery, or rollback error |

## Running on Kubernetes

The [OpenStor Helm chart](/topics/charts/) does not include the migrator, and a per-pod `initContainer` cannot run a multi-node migration: the migrator needs all four source drives mounted in one process, while a StatefulSet pod in a multi-node deployment mounts only its own drives.

Two supported approaches:

- **Offline (recommended):** run the migrator on a migration host with the four source drives attached, then deploy OpenStor on those drives with the [Helm chart](/topics/charts/).
- **One-shot Kubernetes Job:** only when all four source PersistentVolumeClaims can be mounted into one pod at the same time (for example shared RWX storage or node-local volumes that can be attached to one node). Scale the server to zero or install after migration, mount the four source PVCs plus the state and backup PVCs, and pass secrets through environment variables:

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: openstor-migrator
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrator
          image: ghcr.io/openstor/migrator:<reviewed-tag> # use a reviewed release tag, not :canary
          env:
            - name: OPENSTOR_MIGRATOR_SOURCE_CREDENTIALS
              valueFrom:
                secretKeyRef: { name: openstor-migration, key: source-credentials }
            - name: OPENSTOR_MIGRATOR_TARGET_ROOT_CREDENTIALS
              valueFrom:
                secretKeyRef: { name: openstor-migration, key: target-root-credentials }
            - name: OPENSTOR_MIGRATOR_MASTER_KEY
              valueFrom:
                secretKeyRef: { name: openstor-migration, key: master-key, optional: true }
          args:
            - convert
            - --source-root=/drives/disk1
            - --source-root=/drives/disk2
            - --source-root=/drives/disk3
            - --source-root=/drives/disk4
            - --state-dir=/migration/state
            - --backup-dir=/migration/backup
          volumeMounts:
            - { name: disk1, mountPath: /drives/disk1 }
            - { name: disk2, mountPath: /drives/disk2 }
            - { name: disk3, mountPath: /drives/disk3 }
            - { name: disk4, mountPath: /drives/disk4 }
            - { name: state, mountPath: /migration/state }
            - { name: backup, mountPath: /migration/backup }
      volumes:
        - name: disk1
          persistentVolumeClaim: { claimName: data-0-openstor-0 }
        - name: disk2
          persistentVolumeClaim: { claimName: data-0-openstor-1 }
        - name: disk3
          persistentVolumeClaim: { claimName: data-0-openstor-2 }
        - name: disk4
          persistentVolumeClaim: { claimName: data-0-openstor-3 }
        - name: state
          persistentVolumeClaim: { claimName: openstor-migrator-state }
        - name: backup
          persistentVolumeClaim: { claimName: openstor-migrator-backup }
```

The chart's PVC names follow `<volumeClaimTemplate>-<statefulset>-<ordinal>` (for example `data-0-openstor-4` for pool 1's first pod), so confirm the actual names before running the Job. `state` and `backup` must be dedicated empty PVCs outside the source drives; do not use `emptyDir` for the backup. After a successful conversion, run `verify` before starting or scaling the server, and keep the backup PVC until the deployment is accepted.

## Related

- [Kubernetes and Helm overview](/topics/kubernetes/)
- [Helm chart](/topics/charts/)
- [Migrator status and evidence](https://github.com/openstor/migrator/blob/main/docs/status.md)
- [Migrator specification](https://github.com/openstor/migrator/blob/main/docs/specs/2026-12-25-openstor-migrator-spec.md)

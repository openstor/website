+++
title = "S3 API compatibility"
description = "OpenStor S3 compatibility: checksum algorithms and types, streaming integrity, exact object and part limits, conditional operations, GetPart, multipart VersionId, Object Lock event hold, replication, and excluded AWS surfaces."
+++

OpenStor implements an S3-compatible API with explicit capability headers and
fail-closed behavior. Compatibility does not mean every AWS S3 feature is
present. This page describes the modern S3 protocol behavior in the OpenStor
server; [server limits](/topics/limits/) records storage and topology limits,
and [CLI and SDK](/topics/cli-sdk/) explains client behavior; the embedded [OpenStor Console](/topics/dashboard/) talks directly to S3/STS with short-lived STS credentials and SigV4, with exact-origin CORS and the same HTTPS/loopback rules.

## Object and request ceilings

| Item | OpenStor behavior |
| --- | --- |
| Multipart logical object ceiling | **50 TB** = `50,000,000,000,000` bytes (45.474735 TiB) |
| Single `PutObject` / POST request ceiling | **5 TiB** |
| Direct `CopyObject` source ceiling | **5 TiB** logical plaintext size |
| Multipart part size | 5 MiB–**5 GiB**; the last part may be smaller, including 0 B |
| `UploadPartCopy` | Bounded by the **5 GiB** part limit |
| Parts per multipart upload | **10,000** |
| Theoretical 10,000 × 5 GiB part layout | `53,687,091,200,000` bytes = 53.6870912 TB = 48.828125 TiB |

The 50 TB logical object ceiling is separate from the preserved 5 TiB
single-PUT and direct-copy limits. CompleteMultipartUpload and quota accounting
use logical plaintext sizes, not compressed or encrypted physical sizes. A
50 TB object therefore requires multipart upload; it is not uploadable in one
HTTP request. Sparse/arithmetic boundary tests are not a claim of a physical
50 TB transfer.

These are server limits. The embedded [OpenStor Console](/topics/dashboard/) is a
static frontend that uses the browser S3 SDK directly against S3/STS with
short-lived STS credentials and SigV4. It has no separate backend upload-limit
configuration; browser transfers and ZIP downloads remain bounded by these
server limits, browser memory/preview limits, the proxy, and session lifetime.
Use a multipart-capable S3 client for transfers beyond practical browser limits.

## Checksums and streaming integrity

OpenStor supports ten checksum algorithms. Values are base64-encoded raw
digests, not hexadecimal strings.

| Algorithm | Single PUT / UploadPart | Multipart `FULL_OBJECT` | Multipart `COMPOSITE` |
| --- | --- | --- | --- |
| `CRC32` | Yes | Yes | Yes |
| `CRC32C` | Yes | Yes | Yes |
| `CRC64NVME` | Yes | Yes | **No** |
| `SHA1` | Yes | No | Yes |
| `SHA256` | Yes | No | Yes |
| `SHA512` | Yes | No | Yes |
| `MD5` | Yes | No | Yes |
| `XXHASH3` | Yes | No | Yes |
| `XXHASH64` | Yes | No | Yes |
| `XXHASH128` | Yes | No | Yes |

- **Default checksum:** new uploads that do not select an additional checksum
  adopt **CRC64NVME / FULL_OBJECT** (including requests that carry only
  `Content-MD5`). Existing objects without stored checksum state remain valid
  and do not invent one.
- **Content-MD5:** verifies request-body integrity only. It is not persisted as
  `x-amz-checksum-md5` state and does not suppress the selected/default object
  checksum. Selecting `x-amz-checksum-md5` or `x-amz-checksum-algorithm: MD5`
  explicitly selects persistent MD5 state.
- **Multipart checksums:** initiation fixes the algorithm and
  `COMPOSITE`/`FULL_OBJECT` type. `COMPOSITE` hashes the concatenated raw part
  digests and appends `-N`; `FULL_OBJECT` uses CRC linearization for `CRC32`,
  `CRC32C`, and `CRC64NVME`. Every completed part needs exactly one
  selected-algorithm digest; consecutive completed part numbers are required.
- **Streaming:** signed and anonymous unsigned trailer forms
  `STREAMING-UNSIGNED-PAYLOAD-TRAILER` and
  `STREAMING-AWS4-HMAC-SHA256-PAYLOAD-TRAILER` are supported. Decoded bytes are
  hashed, not `aws-chunked` framing. The final zero chunk and trailer are
  drained and verified before metadata or rename commit; malformed chunks,
  duplicate/conflicting selectors, invalid base64, truncation, trailing garbage,
  and cancellation before finalization fail without committing data.
- **XML request integrity:** `DeleteObjects`, `PutObjectRetention`,
  `PutObjectLegalHold`, and `PutBucketLifecycle` accept `Content-MD5` or a
  supported checksum header as body integrity and reject missing or mismatched
  integrity before mutation. Other XML configuration endpoints were not
  broadened and do not reject a missing Content-MD5 or checksum header,
  including `PutBucketVersioning`, object-lock configuration, policy, tagging,
  notification, encryption, replication, `PutObjectTagging`, ACLs,
  `RestoreObject`, and `CompleteMultipartUpload`.
- **Reads and listings:** `GetObject`/`HeadObject` honor
  `x-amz-checksum-mode: ENABLED` for suitable full responses.
  `ListObjects`/`ListObjectsV2`/`ListObjectVersions` expose only
  `ChecksumAlgorithm` and `ChecksumType`, never per-object digest values.
  `GetObjectAttributes` supports `ETag`, `Checksum`, `ObjectParts`,
  `StorageClass`, and `ObjectSize`; `x-amz-max-parts` defaults to 1000 and is
  clamped to 1000, and `x-amz-part-number-marker` accepts 0–10,000. It returns
  XML `<ETag>` without an HTTP `ETag` header.
- **Checksum disabling is diagnostic only:** turning off client checksum
  calculation (`WHEN_REQUIRED`/no-checksum modes) is diagnostic only and is not required configuration for OpenStor. It may be used to isolate a failing client or
  proxy during diagnostics; leave current AWS SDK default checksum behavior
  enabled for normal use.

## Operation support and limitations

### Multipart VersionId

When versioning applies, multipart initiation freezes the selected version ID,
null-version state, and immutable initiation time. OpenStor returns that same
VersionId from `CreateMultipartUpload`, `UploadPart`, `UploadPartCopy`,
`ListParts`, `AbortMultipartUpload`, and each `ListMultipartUploads` upload
entry. Current-version ordering uses initiation time, not completion time. A
stale suspended-null upload that completes after a newer null upload is
rejected with `ConditionalRequestConflict` (`409`) without changing the newer
object. Existing initiation/abort string-returning SDK APIs remain compatible;
additive result APIs expose the VersionId.

### GetPart and completed multipart state

`GetPart` uses `GET /{bucket}/{object}?part&partNumber=N&uploadId=ID` and streams
one part without buffering a 5 GiB part.

- It reads both in-progress and completed uploads and surfaces
  `x-amz-multipart-upload-status: IN_PROGRESS | COMPLETED`, ETag, storage class,
  selected VersionId, and part checksum when requested.
- Completed reads resolve a persisted upload identity to the exact version
  created by that upload, including historical versions. A missing purged
  version or unknown upload fails explicitly; pre-change uploads without the
  persisted identity mapping are rejected rather than guessed.
- The `part` marker is required; `?partNumber=N` without `part` remains
  ordinary object reads. Ranges are within the selected part.
- In-progress reads require `s3:GetIncompleteUpload` in addition to
  `s3:GetObject`/`s3:GetObjectVersion` as appropriate. Non-consecutive
  completed parts fail. SSE-C is rejected for `GetPart`; SSE-S3 is supported.
- Filesystem storage cannot read an overwritten historical completed version;
  distributed/single-pool XL can read an existing historical version. Multi-pool
  selects the upload's existing pool and does not create a new upload elsewhere.
- Archived/transitioned completed objects fail with the documented state error
  instead of returning partial data.

### Conditional operations

Capability response headers advertise implementation support; inspect the
running server instead of assuming an older release has them.

| Operation | Condition | Capability/behavior |
| --- | --- | --- |
| `PutObject`, `CompleteMultipartUpload` | `If-None-Match: *` | `X-OpenStor-Conditional-Writes: v1`; create only when absent |
| `PutObject`, `CompleteMultipartUpload` | `If-Match: "<etag>"`, `If-Match: *` | `X-OpenStor-Conditional-Match: v1`; filesystem or local single-pool erasure; strong ETag or `*` |
| `CopyObject` | destination `If-None-Match: *` | `X-OpenStor-Conditional-Copy: v1`; filesystem or local single-pool erasure |
| `DeleteObject` | strong `If-Match: "<etag>"` | `X-OpenStor-Conditional-Delete: v1`; filesystem or local single-pool erasure |
| `DeleteObjects` | per-item XML `<ETag>` | Strong ETag checks require `s3:GetObject` plus `s3:DeleteObject`; `*` requires only delete permission |

- Conditional writes and completion recheck the destination under the commit
  lock. `If-Match` requires SigV4 with the condition in `SignedHeaders` and both
  `s3:PutObject` and `s3:GetObject`. Weak/list validators, combined condition
  headers, unsupported storage configurations, compressed current objects,
  directories, and placeholder validators fail explicitly.
- Destination conditions belong on `CompleteMultipartUpload`, not initiation or
  individual parts. A failed completion condition does not consume the upload.
  Destination conditions on initiation/parts/abort, bulk deletion, metadata
  mutations, browser POST, and Snowball extraction are rejected. Copy-source
  `x-amz-copy-source-if-match` remains a separate supported condition.
- Conditional `CopyObject` does not make a two-key rename atomic. It rejects
  destination `If-Match`, non-wildcard/multiple `If-None-Match`, explicit
  destination versions, and replication/import headers.
- **Conditional delete outcomes:** a mismatched ETag or a **current delete
  marker** on a conditional delete path returns `412 PreconditionFailed`; an
  authorized absent current object returns `404 NoSuchKey`. Neither deletes an
  object. Ordinary unconditional DELETE keeps its existing missing-object
  `204`. Conditional writes keep their separate contract: a current delete
  marker behaves as absent for write `If-Match` (`404`), not `412`.
- Conditional `DeleteObjects` supports per-item `<ETag>`/`*`, evaluates under
  the delete lock, correlates results by original request index (duplicate
  entries mirror one result), rejects conflicting duplicate conditions with a
  whole-request `400`, and rejects `ETag` plus `VersionId` before mutation.
  Conditional deletion on versioned buckets follows current-key deletion and
  creates a delete marker; it does not purge a historical version.
- Conditional deletion supports filesystem and local single-pool erasure only,
  excluding caches, distributed/multi-pool erasure, gateways, federation,
  replication-configured buckets, explicit versions (including `null`), and
  force-delete/retention-bypass headers. Lifecycle, retention, and legal hold
  still apply.

Policy condition keys `s3:if-match` and `s3:if-none-match` evaluate actual
request values; `s3:GetObjectAttributes`/`s3:GetObjectVersionAttributes` and
`s3:GetIncompleteUpload` extend IAM for the new operations. See
[IAM and bucket policies](/topics/multi-user/).

### ListDirectoryBuckets adaptation

`ListDirectoryBuckets` returns an empty
`ListAllMyDirectoryBucketsResult` (`<Buckets/>`) and validates
`max-directory-buckets` in 0–1000 and continuation-token length 0–1024. A
supplied nonempty token is echoed even on the terminal empty page; clients must
stop on a repeated token. It is a compatibility adaptation using ordinary
SigV4 S3 credentials, not S3 Express session credentials. Bare
`continuation-token` still selects ordinary `ListBuckets` pagination.

## Object Lock event hold

Event hold adds variable event-based retention alongside fixed
`GOVERNANCE`/`COMPLIANCE` retention and legal hold. Bucket `<DefaultRetention>`
supports an event-only default (`Mode` plus `<DefaultEventHold>`), a fixed
default, or both; object `<Retention>` supports `EventHold` and
`EventHoldDuration`. Request headers are `x-amz-object-lock-event-hold: ON|OFF`,
`x-amz-object-lock-event-hold-duration-days`, and
`x-amz-object-lock-event-hold-duration-years`.

- `ON` requires a retention mode and exactly one positive duration from 1–36,500
  days or 1–100 years; an explicit retain-until date must not precede the
  computed floor.
- `OFF` accepts no new duration and either releases an active ON hold or sets a
  fixed retain-until date. Any Object Lock request header suppresses inheritance
  of the entire bucket default.
- Authoritative state is persisted as JSON in
  `X-OpenStor-Internal-s3-event-hold-v1` with mode, ON/OFF state, duration,
  optional explicit minimum, release time, and a high-water retain-until date.
  Reads are side-effect-free; effective dates use
  `max(explicit minimum, previous high-water, now + duration)` while ON and the
  final release date uses `max(explicit minimum, previous high-water, release
  time + stored duration)` while OFF. Shortening never moves the high-water
  date backwards.
- Deletion and overwrite paths (including bulk delete and lifecycle expiry)
  enforce event hold. Legal hold remains independent. Governance bypass follows
  governance rules; compliance cannot be bypassed.
- Policy keys `s3:object-lock-event-hold` (`ON|OFF`) and
  `s3:object-lock-event-hold-duration-days` evaluate request values; years
  convert as 1 year = 365 days. See [Object Lock and retention](/topics/retention/)
  for XML/header examples and authorization details.
- Replication carries event-hold state through authenticated replication fields
  and requires Object Lock on the destination. Source release replicates through
  a dedicated retention update; the destination computes its own final date
  from destination time, stored duration, and existing floors rather than
  copying stale source timestamps.

## Replication behavior

- Advanced replication requests use `X-OpenStor-Source-*` headers and
  `x-openstor-force-delete`; legacy `X-Minio-*` headers are not accepted. Server
  internal `X-OpenStor-Internal-*` metadata is never emitted as HTTP request
  headers.
- Checksum algorithm/type, event hold, source VersionId, and original upload
  identity travel only in bounded authenticated replication fields. Ordinary
  clients cannot set them, and authenticated destination requests require
  `s3:ReplicateObject`.
- Multipart checksum state is replicated through the destination multipart API
  using the original logical part boundaries, destination-computed/verified part
  digests, and standard completion XML. Large multipart objects above 5 TiB use
  this bounded path even without legacy checksum state; per-part metadata maps
  are never sent in headers.
- Source/destination ETag, VersionId, upload identity, checksum/part/logical
  marker, and event-hold state are verified before marking replication
  `COMPLETED`. Failures remain `PENDING`/`FAILED`; retries and cancellation abort
  stale destination uploads.
- **SSE-C background replication is unsupported** because the server does not
  hold the customer key. SSE-S3/local encryption is supported. See
  [bucket replication](/topics/replication/) for configuration and CLI guidance.

## CLI, SDK, and Console guidance

- The default OpenStor CLI clients keep `TrailingHeaders` disabled; explicit
  checksum options require a separately constructed checksum-enabled SDK client.
  This is a client policy, not a requirement to disable checksums on the server.
- **Availability:** the modern APIs and limits on this page exist at the
  reviewed feature commits pinned by the applications as Go commit
  pseudo-versions. `openstor-sdk/v8` and `openstor-kits` are internal libraries
  without independent release tags or artifacts; verify the pseudo-version and
  `go.sum` entries pinned by the application release you consume before relying
  on these APIs. A Go module proxy can only serve a commit that has been pushed.
- At the reviewed OpenStor SDK v8 feature commits, the SDK exposes checksum,
  `GetPart`, multipart VersionId (including additive initiation/abort result
  APIs), event-hold DTOs, conditional copy/completion, and bulk-delete per-item
  ETag options. The SDK object-level ceiling is 50 TB with a 5 TiB unknown-size
  memory estimate; explicit `UploadLimits` can be configured. 32-bit clients
  report an error when `GetObjectAttributes` values exceed the platform `int`
  range; server releases target 64-bit platforms only.
- CLI `cp`, `mirror`, and `retention set` accept `--event-hold` and
  `--event-hold-duration`; `retention info`/`stat` display effective event-hold
  state. CLI returns user-readable errors for event hold, conditional delete,
  and checksum failures, while the embedded Console surfaces server S3/Admin
  error responses directly.
- The embedded Console retains standard S3 Object Lock (retention and legal
  hold) and lifecycle settings. It has no event hold, replication, or ILM
  management page; use CLI, S3, or Admin APIs for OpenStor event hold,
  replication, and ILM management.

## Excluded and unsupported AWS surfaces

The following are deliberately excluded or not implemented; they must fail
explicitly rather than falling through to another S3 operation:

- **KMS and external encryption:** SSE-KMS, DSSE-KMS, external KMS,
  `UpdateObjectEncryption`, KMS-specific checksum/replication semantics, and
  KMS encryption contexts. Local SSE-S3 and SSE-C are supported where documented.
- **S3 Express / directory buckets:** real S3 Express One Zone endpoints,
  `CreateSession` (`GET` and `POST ?session` return `501`), session credentials,
  and `s3express:ListAllMyDirectoryBuckets`. `ListDirectoryBuckets` is the empty
  compatibility adaptation above.
- **Annotations and metadata surfaces:** S3 object annotations (the SDK
  `AnnotationDirective` is not reintroduced), S3 Metadata/Tables/Vectors,
  access points, Object Lambda, `WriteGetObjectResponse`, and
  `?rename` (501; use copy plus conditional delete without claiming atomicity).
- **Other APIs:** S3 Select (including `<Type>SELECT</Type>` restore returns
  501; normal `<Days>` RestoreObject remains), Inventory, Storage Lens, ABAC,
  public-access-block/ownership controls, bucket default storage-class APIs,
  ObjectTorrent, and unsupported bucket configuration operations (ACLs are
  compatibility placeholders; per-bucket CORS is not implemented; see
  [server limits](/topics/limits/)).
- **Unsupported conditional/mutation forms:** conditions on initiation, parts,
  abort, metadata updates, browser POST, Snowball extraction, and multi-pool or
  distributed topologies where not advertised; wildcard/weak/list validators
  and unsupported explicit-version/import combinations fail with the documented
  `400`/`501` errors.

See [OpenStor server limits](/topics/limits/), [versioning](/topics/versioning/),
[Object Lock and retention](/topics/retention/),
[bucket replication](/topics/replication/), and [CLI and SDK](/topics/cli-sdk/).
Sources for the implementation contract:
[checksum codecs and matrix](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/pkg/s3/checksum/algorithm.go),
[checksum metadata](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/pkg/s3/checksum/metadata.go),
[object/part limits](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/internal/storage/types/constants.go),
[conditional match/delete](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/internal/s3api/object-conditional-match.go),
[event hold state](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/pkg/bucket/object/lock/event_hold.go),
and [GetPart](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/internal/s3api/object-part-handler.go).

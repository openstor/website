+++
title = "OpenStor server limits and S3 compatibility"
description = "These limits describe this repository's server implementation. A gateway's upstream service, a client, a reverse proxy, available storage and configured quotas can impose lower..."
+++

These limits describe this repository's server implementation. A gateway's
upstream service, a client, a reverse proxy, available storage and configured
quotas can impose lower limits. Check the source and release used by your
deployment; S3 compatibility does not mean that every AWS S3 feature is present.

## Erasure topology and quorum

An erasure set contains **4–16 drives**. A single local drive uses the filesystem
backend without erasure redundancy. Larger deployments form multiple sets;
endpoint counts must divide into supported set sizes and satisfy the endpoint
layout checks. The drive minimum applies to a set, not to every server. For
example, four servers with one drive each can form one four-drive set.

For an object's set, let `N` be the total shards, `P` the parity shards and
`D = N - P` the data shards. Object reads require `D` valid shards. Object writes
require `D`, or `D + 1` when data and parity counts are equal. Metadata operations
also require their own quorum; drive counts alone do not guarantee availability.
Node-failure tolerance depends on the placement of each set's shards across nodes.

Default STANDARD parity is `EC:2` for 4–5 drives, `EC:3` for 6–7 drives and `EC:4`
for 8–16 drives. Changing a storage class changes parity for new objects, not the
layout of existing objects. See [storage classes](/topics/erasure-storage-class/),
[distributed deployment](/topics/distributed/) and the
[sizing examples](/topics/distributed-sizing/).

Source: [set sizes and layout](https://github.com/openstor/openstor/blob/main/internal/server/endpoint-ellipses.go),
[object quorum](https://github.com/openstor/openstor/blob/main/internal/storage/xl/erasure-metadata.go),
[storage-class defaults](https://github.com/openstor/openstor/blob/main/internal/config/storageclass/storage-class.go).

## S3 request limits

| Item | Server limit |
| --- | --- |
| Multipart logical object ceiling | **50 TB** = `50,000,000,000,000` bytes (45.474735 TiB) |
| Single `PutObject` / POST request ceiling | **5 TiB** |
| Direct `CopyObject` source ceiling | **5 TiB** logical plaintext size |
| Minimum object size | 0 B |
| Multipart part size | 5 MiB–**5 GiB**; the last part may be smaller, including 0 B |
| `UploadPartCopy` | Bounded by the **5 GiB** part limit |
| Parts per multipart upload | **10,000 parts** maximum |
| Theoretical 10,000 × 5 GiB part layout | `53,687,091,200,000` bytes = 53.6870912 TB = 48.828125 TiB |
| Entries per object/version listing response | 4,500 |
| Parts per list-parts response | 10,000 |
| Default page size for list-multipart-uploads | 10,000 |

The 50 TB logical ceiling is separate from the preserved 5 TiB single-PUT and
direct-CopyObject limits. Multipart completion and quota accounting use logical
plaintext sizes, not compressed or encrypted physical sizes. A 50 TB object
requires multipart upload; it is not uploadable in one HTTP request. The
10,000 × 5 GiB part layout capacity is larger than the logical object ceiling.
Server release targets are 64-bit only; 32-bit SDK clients report an error when
`GetObjectAttributes` sizes overflow platform `int`.

TiB, GiB and MiB are binary units. Clients may request smaller pages; always
follow truncation markers or continuation tokens instead of assuming one page
contains every result. The upload-list value is the default when `max-uploads`
is omitted; explicit pagination and backend behavior may differ. These are
implementation values, not measured capacity
or throughput guarantees. Bucket and object counts remain constrained by storage,
metadata workload and operational resources.

Source: [object/part size constants](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/internal/storage/types/constants.go),
[response limits](https://github.com/openstor/openstor/blob/main/internal/s3api/api-response.go), [metacache block size](https://github.com/openstor/openstor/blob/main/internal/metacache/metacache.go)
and [request argument parsing](https://github.com/openstor/openstor/blob/main/internal/s3api/api-resources.go).

New uploads without an explicit additional checksum default to CRC64NVME /
FULL_OBJECT and use streaming integrity for signed and unsigned trailers; see
[S3 API compatibility](/topics/s3-api-compatibility/) for the ten-algorithm
matrix, streaming behavior, multipart VersionId, GetPart, and conditional
operations. Disabling client checksums is **diagnostic only** and is never
required configuration.

### Embedded Console limits

Browser uploads and downloads are handled by the embedded static
[OpenStor Console](/topics/dashboard/) served by the optional `--console-address`
management listener. The Console uses the browser S3 SDK directly with short-lived
STS credentials and SigV4; it has no separate backend service, standalone image,
or independent upload-limit configuration. Browser transfers and ZIP downloads
are therefore bounded by the server's S3 request limits above, browser memory and
preview limits, the reverse proxy, and the configured session lifetime or
active-session cap. The server's **50 TB** logical object ceiling and **5 TiB**
single-PUT ceiling are not browser-upload guarantees; use a multipart-capable S3
client for large transfers. Retained Console pages include standard S3
Object Lock (retention and legal hold) and lifecycle settings; OpenStor
event hold, replication, and ILM remain managed with the OpenStor CLI, Admin
API, or S3 APIs rather than a Console page.

## Conditional object writes

Conditional writes apply to ordinary `PutObject` and `CompleteMultipartUpload`.
The destination check and final commit share the destination write lock. Read
the capabilities advertised by the running server; source support does not mean
an older release includes it.

In the browser Console, copy, move, and rename refuse a destination that is
already present when verified. Where atomic conditional writes are supported
the Console uses `If-None-Match: *` so the server enforces create-only
atomically. On topologies without atomic conditional writes (Distributed
Erasure and multiple server pools) the Console performs a best-effort absence
pre-check (`ListObjectsV2` for ordinary keys, `HeadObject` for keys starting
with `/`) and then sends non-conditional requests, so a concurrent external
writer can still race between the pre-check and the copy. The pre-check requires
destination `s3:ListBucket`; `403 AccessDenied` is never treated as proof of
absence. Without it the Console returns an explicit error and copies or deletes
nothing. Where atomic
conditional writes are supported, source deletion on move and rename uses
`If-Match`; if the server declines conditional source deletion with `501` (for
example on replication-configured buckets), the Console keeps the source, never
falls back to an unconditional source delete, and reports the copied destination
as partial (`copied: true` in the transfer UI) rather than success.

| Condition | Meaning | Capability response header | Supported storage |
| --- | --- | --- | --- |
| `If-None-Match: *` | Create only if the current object does not exist | `X-OpenStor-Conditional-Writes: v1` | Filesystem or single-pool erasure |
| `If-Match: "<etag>"` | Replace only if the current object's ETag matches | `X-OpenStor-Conditional-Match: v1` | Filesystem or **local** single-pool erasure |
| `If-Match: *` | Replace only if a supported current object exists | `X-OpenStor-Conditional-Match: v1` | Same as the ETag match condition |

Neither capability is advertised for gateways, multiple pools, write-back
cache, or uninitialized storage. Distributed erasure does not advertise the new
match capability; the existing create-only capability is unchanged. Supported
write-through caches delegate matching and commit to origin storage and
invalidate the cached entry after a successful conditional PUT.

### Matching the current object

Send the ETag returned by GET or HEAD as one strong, case-sensitive, opaque tag.
Quoted tags and the customary bare S3 ETag form are accepted, including multipart
ETags. Weak tags and tag lists are not implemented. The check always selects the
current object; explicit destination `versionId` and replication/import source
headers are not supported with `If-Match`. On versioned erasure storage, a
successful write creates a new version according to the bucket configuration;
an older live version does not satisfy the condition when the current version
is a delete marker.

The new match capability requires Signature V4, including presigned or streaming
PUT, with `if-match` in `SignedHeaders`. The principal must have both
`s3:PutObject` and `s3:GetObject` permission. Authorization is rechecked with the
current object's stored tags under the commit lock, before returning a match or
absence result. Signature V2, anonymous requests and unsigned conditions are
rejected. These requirements do not change the existing create-only contract.

Plain and multipart validators, including the validators exposed for supported
SSE-S3 and SSE-C objects, are supported. The old object's encryption metadata
determines its validator; encryption headers on the new upload do not determine
the old ETag. Key-unsealing errors remain errors rather than being treated as a
mismatch. Compressed current objects, filesystem directory objects and missing
or fallback validators are rejected with `501`; they do not provide a supported
validator contract, even with `If-Match: *`.

| Result | Response |
| --- | --- |
| Existing object has a different ETag | `412 PreconditionFailed` |
| Current object is absent or a delete marker | `404 NoSuchKey` |
| Read/write authorization or condition signature is missing | `403 AccessDenied` |
| Empty, duplicate or malformed match header; both condition headers present | `400 InvalidRequest` |
| Unsupported condition form, operation, storage configuration or current-object shape | `501 NotImplemented` |

An ETag is not a unique version ID. Rewriting the same content, metadata-only
changes or an A-to-B-to-A sequence can retain or restore the same validator.
Applications requiring a unique state transition should include a generation
value in the object contents. Ordinary unconditional writes remain available;
all writers in an optimistic concurrency workflow must use the appropriate
condition. Preserve a conditional failure instead of retrying with an
unconditional overwrite.

### Multipart and unsupported operations

Attach the destination condition to **CompleteMultipartUpload**, not to
initiation or individual parts. A failed condition does not consume the upload;
the application can explicitly retry completion with a newly obtained ETag or
abort it. Slow multipart completion can have an HTTP `200` response containing
an XML `<Error>` after keepalive whitespace; clients must inspect the response
body as required by the existing completion protocol.

Destination `If-Match` and `If-None-Match` are explicitly rejected on
multipart initiation/parts/abort, bulk deletion, object metadata mutations, browser
POST and Snowball extraction. The existing `x-amz-copy-source-if-match` checks
the copy source and remains a separate supported header. GET/HEAD conditions
are also unchanged.

SDK automatic multipart uploads must preserve the condition through completion.
OpenStor SDK v7.3.4 sends these conditions at initiation and discards
them during automatic completion; this server rejects that initiation with
`501` rather than accepting an unconditional result. Use an SDK containing the
[multipart-condition forwarding fix](https://github.com/openstor/openstor-sdk/pull/13), direct conditional completion, or a single
PUT where applicable. An SDK containing that fix supports these conditions for
ordinary HTTP uploads and HTTP automatic multipart uploads; RDMA uploads return
`InvalidArgument` for `If-Match` or `If-None-Match` because the native interface
cannot forward them. Do not remove the condition to work around this error.

The create-only capability is newer than `RELEASE.2026-10-07T14-09-17Z`; the match
capability is newer than `RELEASE.2026-11-25T20-30-00Z`. Verify the selected release.
Sources: [create-only contract](https://github.com/openstor/openstor/blob/main/internal/s3api/object-conditional-write.go),
[match contract](https://github.com/openstor/openstor/blob/main/internal/s3api/object-conditional-match.go) and
[unsupported operation guards](https://github.com/openstor/openstor/blob/main/internal/s3api/object-write-condition-routes.go).

### Conditional copy

`X-OpenStor-Conditional-Copy: v1` separately advertises `CopyObject` with one
destination `If-None-Match: *`. It requires SigV4 with `if-none-match` in
`SignedHeaders`, a filesystem or **local** single-pool erasure backend, no
object cache and no bucket federation. Gateway, distributed and multi-pool
backends are unsupported. The existing create-only PUT/completion capability
does not advertise conditional copy.

The destination existence check and commit share its namespace write lock.
An existing destination, including a zero-byte object, fails with `412` and
is preserved. Source-copy conditions, source authorization, metadata/tag
directives and encryption retain their ordinary copy semantics. The operation
does not delete the source or make a later rename atomic. Destination
`If-Match`, non-wildcard or multiple `If-None-Match` values, explicit destination
versions and replication/import headers are rejected with `501`.

## Conditional object deletion

`X-OpenStor-Conditional-Delete: v1` advertises a separate, limited `DeleteObject`
contract: one strong `If-Match` ETag (quoted or bare), signed by SigV4 or a SigV4
presigned request. Both `s3:GetObject` and `s3:DeleteObject` must authorize the
current object's stored tags. The backend repeats authorization and the ETag
comparison while holding the same namespace write lock through final deletion.
A stale validator or a **current delete marker** returns `412
PreconditionFailed`; an authorized absent current object returns `404
NoSuchKey`. Neither outcome deletes an object. An ordinary DELETE without a
condition retains its existing missing-object `204` behavior, and conditional
writes keep their separate missing/delete-marker `404` contract. Conditional
`DeleteObjects` supports per-item XML `<ETag>`/`*`; `ETag` plus `VersionId` is
rejected before mutation with a whole-request `400`, duplicate/conflicting
conditions are rejected, and results correlate by original request index.

This contract supports filesystem storage and local single-pool erasure storage.
It rejects any cache, distributed or multi-pool erasure, gateways, federation,
buckets with replication rules, explicit `versionId` (including `null`),
replication/import headers, force deletion or retention-bypass headers, wildcard
`If-Match: *`, `If-None-Match`, weak tags and ETag lists. Duplicate or conflicting conditions are malformed requests. The
current-object ETag restrictions described above also apply: directories,
placeholder/absent metadata and compressed current objects cannot be conditionally
deleted. The deletion capability does not change the existing conditional-write
capabilities or add conditions to tags, metadata or multipart abort.

For a versioned bucket, conditional deletion follows ordinary current-key deletion
and creates a delete marker; it does not permanently delete the selected historical
version or bypass retention. ETags identify content according to the existing S3
validator contract, not a unique mutation revision. In particular, another write
with the same ETag is not distinguished by this condition.

A client can use conditional copy followed by conditional deletion for a rename.
These remain two operations: if the source ETag changes after the copy, deletion fails
and the copied destination remains. There is no atomic two-key rename or automatic
rollback of the destination; report the partial outcome and require a fresh read
before retrying. See the [conditional deletion implementation](https://github.com/openstor/openstor/blob/main/internal/s3api/object-conditional-delete.go).

## Partial or unavailable S3 features

- **Excluded encryption and modern surfaces:** SSE-KMS, DSSE-KMS, external KMS,
  `UpdateObjectEncryption`, KMS encryption contexts, S3 Express One Zone
  directory buckets, `CreateSession`, real directory-bucket listing/session
  credentials, annotations, S3 Metadata/Tables/Vectors, access points, Object
  Lambda, `WriteGetObjectResponse`, `?rename`, Inventory, Storage Lens, ABAC,
  public-access-block/ownership controls, bucket default storage-class APIs,
  and S3 Select are excluded or unsupported. See
  [S3 API compatibility](/topics/s3-api-compatibility/) for exact rejected
  forms; unsupported operations fail explicitly rather than falling through.
- **Bucket/Object ACLs:** compatibility handlers accept private access and return
  a dummy owner `FULL_CONTROL` ACL. They do not implement AWS ACL grants; use
  [IAM and bucket policies](/topics/multi-user/) for authorization. See
  [ACL handlers](https://github.com/openstor/openstor/blob/main/internal/s3api/acl-handlers.go).
- **Per-bucket CORS configuration:** not implemented; the compatibility GET
  returns `NoSuchCORSConfiguration`. Browser S3/STS cross-origin requests from the
  embedded Console are served only for the exact Console public origin (derived
  from `OPENSTOR_CONSOLE_PUBLIC_URL` or `--console-address`). There is no
  server-level origin allowlist or wildcard `*` CORS mode, and per-bucket CORS XML
  does not override this. Non-browser S3 clients are not subject to browser CORS
  preflights. See the
  [CORS middleware](https://github.com/openstor/openstor/blob/main/internal/s3api/fiber_app.go)
  and the [Console guide](/topics/dashboard/).
- **BucketWebsite, BucketAnalytics, BucketMetrics, BucketLogging and
  BucketRequestPayment:** full AWS behavior is not implemented. Some routes
  return compatibility responses, which do not establish feature support. Use
  a web server for website hosting, [Prometheus](/topics/prometheus/)
  for metrics and [audit logging](/topics/logging/) for audit events.
  [Bucket notifications](/topics/notifications/) serve event delivery;
  they do not reproduce S3 access-log semantics.
- **ObjectTorrent:** not implemented.
- **Lifecycle tier transition and restore:** supported only on a local,
  single-pool erasure server; see the [lifecycle guide](/topics/lifecycle/)
  for target requirements and restore restrictions.

The [S3 route table](https://github.com/openstor/openstor/blob/main/internal/s3api/fiber_api_router.go) and
[compatibility handlers](https://github.com/openstor/openstor/blob/main/internal/s3api/dummy-handlers.go) are the source of truth for
these endpoints. Report missing functionality in
[OpenStor issues](https://github.com/openstor/openstor/issues).

## Object names

Filesystem and NAS deployments inherit restrictions from their host filesystem.
On Windows, characters such as `^*|\\/&\";` may be unavailable in filenames; this
is not an exhaustive cross-platform list. Validate names against the backend
and clients used by your deployment.

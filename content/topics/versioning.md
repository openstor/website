+++
title = "Bucket Versioning Guide"
description = "OpenStor versioning is designed to keep multiple versions of an object in one bucket. For example, you could store spark.csv (version ede336f2) and spark.csv (version fae684da)..."
+++

OpenStor versioning is designed to keep multiple versions of an object in one bucket. For example, you could store `spark.csv` (version `ede336f2`) and `spark.csv` (version `fae684da`) in a single bucket. Versioning protects you from unintended overwrites, deletions, to apply retention policies and archive your objects.

To custom data retention and storage usage, use object versioning with object lifecycle management.  If you have an object expiration lifecycle policy in your non-versioned bucket and you want to maintain the same permanent delete behavior when on versioning-enabled bucket, you must add a noncurrent expiration policy. The noncurrent expiration lifecycle policy will manage the deletes of the noncurrent object versions in the versioning-enabled bucket. (A version-enabled bucket maintains one current and zero or more noncurrent object versions.)

Versioning must be explicitly enabled on a bucket, versioning is not enabled by default. Object locking enabled buckets have versioning enabled automatically. Enabling and suspending versioning is done at the bucket level.

Only OpenStor generates version IDs, and they can't be edited. Version IDs are simply of `DCE 1.1 v4 UUID 4` (random data based), UUIDs are 128 bit numbers which are intended to have a high likelihood of uniqueness over space and time and are computationally difficult to guess. They are globally unique identifiers which can be locally generated without contacting a global registration authority. UUIDs are intended as unique identifiers for both mass tagging objects with an extremely short lifetime and to reliably identifying very persistent objects across a network.

When you PUT an object in a versioning-enabled bucket, the noncurrent version is not overwritten. The following figure shows that when a new version of `spark.csv` is PUT into a bucket that already contains an object with the same name, the original object (ID = `ede336f2`) remains in the bucket, OpenStor generates a new version (ID = `fae684da`), and adds the newer version to the bucket.

![put](/docs-assets/bucket/versioning/versioning_PUT_versionEnabled.png)

This means accidental overwrites or deletes of objects are protected, allows previous version of on object to be retrieved.

When you DELETE an object, all versions remain in the bucket and OpenStor adds a delete marker, as shown below:

![delete](/docs-assets/bucket/versioning/versioning_DELETE_versionEnabled.png)

Now the delete marker becomes the current version of the object. GET requests by default always retrieve the latest stored version. So performing a simple GET object request when the current version is a delete marker would return `404` `The specified key does not exist` as shown below:

![get](/docs-assets/bucket/versioning/versioning_GET_versionEnabled.png)

GET requests by specifying a version ID as shown below, you can retrieve the specific object version `fae684da`.

![get_version_id](/docs-assets/bucket/versioning/versioning_GET_versionEnabled_id.png)

To permanently delete an object you need to specify the version you want to delete, only the user with appropriate permissions can permanently delete a version.  As shown below DELETE request called with a specific version id permanently deletes an object from a bucket. Delete marker is not added for DELETE requests with version id.

![delete_version_id](/docs-assets/bucket/versioning/versioning_DELETE_versionEnabled_id.png)

## Concepts
- All Buckets on OpenStor are always in one of the following states: unversioned (the default) and all other existing deployments, versioning-enabled, or versioning-suspended.
- Versioning state applies to all of the objects in the versioning enabled bucket. The first time you enable a bucket for versioning, objects in the bucket are thereafter always versioned and given a unique version ID.
- Existing or newer buckets can be created with versioning enabled and eventually can be suspended as well. Existing versions of objects stay as is and can still be accessed using the version ID.
- All versions, including delete-markers should be deleted before deleting a bucket.
- **Versioning feature is only available in erasure coded and distributed erasure coded setups**.

## How to configure versioning on a bucket
Each bucket created has a versioning configuration associated with it. By default bucket is unversioned as shown below
```
<VersioningConfiguration xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
</VersioningConfiguration>
```

To enable versioning, you send a request to OpenStor with a versioning configuration with Status set to `Enabled`.
```
<VersioningConfiguration xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Status>Enabled</Status>
</VersioningConfiguration>
```

Similarly to suspend versioning set the configuration with Status set to `Suspended`.
```
<VersioningConfiguration xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Status>Suspended</Status>
</VersioningConfiguration>
```

Only users with explicit permissions or the root credential can configure the versioning state of any bucket.

## Configure versioning with OpenStor CLI or OpenStor SDK

Use your configured OpenStor CLI alias and an existing bucket:

```sh
openstor-cli version enable store/my-bucketname
openstor-cli version info store/my-bucketname
```

For an initialized [OpenStor Go SDK](https://github.com/openstor/openstor-sdk) client,
call `SetBucketVersioning(ctx, bucket, openstor.BucketVersioningConfiguration{Status: "Enabled"})`
and check its returned error. `GetBucketVersioning` reads the current configuration.
The Go package name is `openstor`; import it from `github.com/openstor/openstor-sdk/v8`.

OpenStor does not publish the `io.openstor` Java SDK shown in inherited examples.
For Java applications, use a separately maintained S3 client and verify its
operations against your OpenStor deployment.

## Multipart uploads and version IDs

When a bucket is versioning-enabled or versioning-suspended, multipart
initiation freezes the selected version ID, null-version state, and immutable
initiation time. OpenStor returns that same VersionId on:

- `CreateMultipartUpload` response headers;
- `UploadPart` and `UploadPartCopy` response headers;
- `ListParts` response headers;
- `AbortMultipartUpload` response headers (captured before metadata removal);
- each `ListMultipartUploads` upload entry in the response body.

Current-version ordering uses initiation time, not completion time: a
later-initiated upload becomes current even if an earlier-initiated upload
completes last. In a versioning-suspended bucket, an older null upload that
completes after a newer null upload is rejected with
`ConditionalRequestConflict` (`409`) and leaves the newer object and metadata
unchanged. Existing OpenStor SDK string-returning initiation/abort APIs remain
compatible; additive result APIs expose the VersionId and initiation time.

Completed uploads persist an upload identity so `GetPart` can resolve the exact
version created by an upload, including historical versions. See
[S3 API compatibility](/topics/s3-api-compatibility/) for `GetPart` limits and
multipart VersionId guidance.

## Versioned deletes, conditional deletes, and delete markers

An ordinary `DeleteObject` without a version ID on a versioning-enabled bucket
creates a delete marker as the current version. A version-specific DELETE
permanently removes that version instead. Conditional current-object deletion
and bulk `DeleteObjects` follow these version rules:

- Conditional `DeleteObject`/`DeleteObjects` `<ETag>` evaluation always targets
  the **current live version**. An `ETag` plus `VersionId` combination is
  rejected before mutation with a whole-request `400`; it does not evaluate a
  historical validator or purge a historical version.
- On conditional delete paths, a stale ETag or a **current delete marker**
  (`DeleteMarker`) produces `412 PreconditionFailed`; an authorized absent
  current object produces `404 NoSuchKey`. Conditional writes retain their separate contract,
  where a current delete marker behaves as absent (`404`) for `If-Match`.
- Conditional deletion on a versioned bucket follows ordinary current-key
  deletion and creates a delete marker; it does not purge historical versions,
  bypass retention/legal hold/event hold, or convert into a replication/import
  delete.
- Results for batch deletion correlate to original request indices; exact
  duplicate entries execute once and mirror the result, and conflicting
  duplicate conditions reject the whole request before mutation.

For event-hold and fixed retention behavior on version histories, see
[Object Lock and retention](/topics/retention/).

## Explore Further
- [OpenStor Go SDK](https://github.com/openstor/openstor-sdk)
- [S3 API compatibility](/topics/s3-api-compatibility/)
- [Object retention](/topics/retention/)
- [OpenStor Administration](https://github.com/openstor/openstor-cli/blob/main/docs/administration.md)
- [OpenStor documentation](/topics/)

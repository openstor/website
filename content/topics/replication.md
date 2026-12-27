+++
title = "Bucket Replication Guide"
description = "Bucket replication is designed to replicate selected objects in a bucket to a destination bucket."
+++

Bucket replication is designed to replicate selected objects in a bucket to a destination bucket.

To replicate objects in a bucket to a destination bucket on a target site either in the same cluster or a different cluster, start by enabling [versioning](/topics/versioning/) for both source and destination buckets. Finally, the target site and the destination bucket need to be configured on the source OpenStor server. This page covers the server and CLI behavior; see [S3 API compatibility](/topics/s3-api-compatibility/) for the complete modern protocol contract.

## Highlights
- Supports source and destination buckets to have the same name unlike AWS S3, addresses variety of usecases such as *Splunk*, *Veeam* site to site DR.
- Supports object locking/retention across source and destination buckets natively out of the box, unlike AWS S3.
- Simpler implementation than [AWS S3 Bucket Replication Config](https://docs.aws.amazon.com/AmazonS3/latest/dev/replication-add-config.html) with requirements such as IAM Role, AccessControlTranslation, Metrics and SourceSelectionCriteria are not needed with OpenStor.
- Active-Active replication

## How to use?
Ensure that versioning is enabled on the source and target buckets with `openstor-cli version` command. If object locking is required, the buckets should have been created with `openstor-cli mb --with-lock`

Create a replication target on the source cluster as shown below:

```
openstor-cli admin bucket remote add myopenstor/srcbucket https://accessKey:secretKey@replica-endpoint:9000/destbucket --service replication --region us-east-1
Role ARN = 'arn:openstor:replication:us-east-1:c5be6b16-769d-432a-9ef1-4567081f3566:destbucket'
```

>  The user running the above command needs *s3:GetReplicationConfiguration* and *s3:GetBucketVersioning* permission on the source cluster. We do not recommend running root credentials/super admin with replication, instead create a dedicated user. The access credentials used at the destination requires *s3:ReplicateObject* permission.

The following minimal permission policy is needed by admin user setting up replication on the `source`:
```
{
 "Version": "2012-10-17",
 "Statement": [
  {
    "Action": [
        "admin:SetBucketTarget",
        "admin:GetBucketTarget"
    ],
    "Effect": "Allow",
    "Sid": ""
  },
  {
   "Effect": "Allow",
   "Action": [
    "s3:GetReplicationConfiguration",
    "s3:PutReplicationConfiguration",
    "s3:ListBucket",
    "s3:ListBucketMultipartUploads",
    "s3:GetBucketLocation",
    "s3:GetBucketVersioning"
   ],
   "Resource": [
    "arn:aws:s3:::srcbucket"
   ]
  }
 ]
}
```

The access key provided for the replication *target* cluster should have these minimal permissions:
```
{
 "Version": "2012-10-17",
 "Statement": [
  {
   "Effect": "Allow",
   "Action": [
    "s3:GetReplicationConfiguration",
    "s3:ListBucket",
    "s3:ListBucketMultipartUploads",
    "s3:GetBucketLocation",
    "s3:GetBucketVersioning",
    "s3:GetBucketObjectLockConfiguration"
   ],
   "Resource": [
    "arn:aws:s3:::destbucket"
   ]
  },
  {
   "Effect": "Allow",
   "Action": [
    "s3:GetReplicationConfiguration",
    "s3:ReplicateTags",
    "s3:AbortMultipartUpload",
    "s3:GetObject",
    "s3:GetObjectVersion",
    "s3:GetObjectVersionTagging",
    "s3:PutObject",
    "s3:DeleteObject",
    "s3:ReplicateObject",
    "s3:ReplicateDelete"
   ],
   "Resource": [
    "arn:aws:s3:::destbucket/*"
   ]
  }
 ]
}
```
Please note that the permissions required by the admin user on the target cluster can be more fine grained to exclude permissions like "s3:ReplicateDelete", "s3:GetBucketObjectLockConfiguration" etc depending on whether delete replication rules are set up or if object locking is disabled on `destbucket`. The above policies assume that replication of objects, tags and delete marker replication are all enabled on object lock enabled buckets. A sample script to setup replication is provided [here](/docs-assets/bucket/replication/setup_replication.sh)

Once successfully created and authorized, the `openstor-cli admin bucket remote add` command generates a replication target ARN.  This command lists all the currently authorized replication targets:
```
openstor-cli admin bucket remote ls myopenstor/srcbucket --service "replication"
Role ARN = 'arn:openstor:replication:us-east-1:c5be6b16-769d-432a-9ef1-4567081f3566:destbucket'
```

The replication configuration can now be added to the source bucket by applying the json file with replication configuration. The Role ARN above is passed in as a json element in the configuration.

```json
{
  "Role" :"arn:openstor:replication:us-east-1:c5be6b16-769d-432a-9ef1-4567081f3566:destbucket",
  "Rules": [
    {
      "Status": "Enabled",
      "Priority": 1,
      "DeleteMarkerReplication": { "Status": "Disabled" },
      "DeleteReplication": { "Status": "Disabled" },
      "Filter" : {
        "And": {
            "Prefix": "Tax",
            "Tags": [
                {
                "Key": "Year",
                "Value": "2019"
                },
                {
                "Key": "Company",
                "Value": "AcmeCorp"
                }
            ]
        }
      },
      "Destination": {
        "Bucket": "arn:aws:s3:::destbucket",
        "StorageClass": "STANDARD"
      }
    }
  ]
}
```

The replication configuration follows [AWS S3 Spec](https://docs.aws.amazon.com/AmazonS3/latest/dev/replication-add-config.html). Any objects uploaded to the source bucket that meet replication criteria will now be automatically replicated by the OpenStor server to the remote destination bucket. Replication can be disabled at any time by disabling specific rules in the configuration or deleting the replication configuration entirely.

When object locking is used in conjunction with replication, both source and destination buckets needs to have [object locking](/topics/) enabled. Similarly objects encrypted on the server side, will be replicated if destination also supports encryption.

Replication status can be seen in the metadata on the source and destination objects. On the source side, the `X-Amz-Replication-Status` changes from `PENDING` to `COMPLETED` or `FAILED` after replication attempt either succeeded or failed respectively. On the destination side, a `X-Amz-Replication-Status` status of `REPLICA` indicates that the object was replicated successfully. Any replication failures are automatically re-attempted during a periodic disk scanner cycle.

To perform bi-directional replication, repeat the above process on the target site - this time setting the source bucket as the replication target. It is recommended that replication be run in a system with atleast two CPU's available to the process, so that replication can run in its own thread.

![put](/docs-assets/bucket/replication/PUT_bucket_replication.png)

![head](/docs-assets/bucket/replication/HEAD_bucket_replication.png)

## OpenStor Extension
### Replicating Deletes

Delete marker replication is allowed in [AWS V1 Configuration](https://aws.amazon.com/blogs/storage/managing-delete-marker-replication-in-amazon-s3/) but not in V2 configuration. The OpenStor implementation above is based on V2 configuration, however it has been extended to allow both DeleteMarker replication and replication of versioned deletes with the `DeleteMarkerReplication` and `DeleteReplication` fields in the replication configuration above. By default, this is set to `Disabled` unless the user specifies it while adding a replication rule.

When an object is deleted from the source bucket, the corresponding replica version will be marked deleted if delete marker replication is enabled in the replication configuration. Replication of deletes that specify a version id (a.k.a hard deletes) can be enabled by setting the `DeleteReplication` status to enabled in the replication configuration. This is a OpenStor specific extension that can be enabled using the `openstor-cli replicate add` or `openstor-cli replicate edit` command with the --replicate "delete" flag.

Note that due to this extension behavior, AWS SDK's may not support the extension functionality pertaining to replicating versioned deletes.

To add a replication rule allowing both delete marker replication, versioned delete replication or both specify the --replicate flag with comma separated values as in the example below.

Additional permission of "s3:ReplicateDelete" action would need to be specified on the access key configured for the target cluster if Delete Marker replication or versioned delete replication is enabled.
```
openstor-cli replicate add myopenstor/srcbucket/Tax --priority 1 --arn "arn:openstor:replication:us-east-1:c5be6b16-769d-432a-9ef1-4567081f3566:destbucket" --tags "Year=2019&Company=AcmeCorp" --storage-class "STANDARD" --remote-bucket "destbucket" --replicate "delete,delete-marker"
Replication configuration applied successfully to myopenstor/srcbucket.
```

> NOTE: Both source and target instance need to be upgraded to latest release to take advantage of Delete marker replication.

Status of delete marker replication can be viewed by doing a GET/HEAD on the object version - it will return a `X-OpenStor-Replication-DeleteMarker-Status` header and http response code of `405`. In the case of permanent deletes, if the delete replication is pending or failed to propagate to the target cluster, GET/HEAD will return additional `X-OpenStor-Replication-Delete-Status` header and a http response code of `405`.

![delete](/docs-assets/bucket/replication/DELETE_bucket_replication.png)

The status of replication can be monitored by configuring event notifications on the source and target buckets using `openstor-cli event add`.On the source side, the `s3:PutObject`, `s3:Replication:OperationCompletedReplication` and `s3:Replication:OperationFailedReplication` events show the status of replication in the `X-Amz-Replication-Status` metadata.

On the target bucket, `s3:PutObject` event shows `X-Amz-Replication-Status` status of `REPLICA` in the metadata. Additional metrics to monitor backlog state for the purpose of bandwidth management and resource allocation are exposed via Prometheus - see /topics/prometheus-list/ for more details.

### Sync/Async Replication
By default, replication is completed asynchronously. If synchronous replication is desired, set the --sync flag while adding a
remote replication target using the `openstor-cli admin bucket remote add` command
```
 openstor-cli admin bucket remote add myopenstor/srcbucket https://accessKey:secretKey@replica-endpoint:9000/destbucket --service replication --region us-east-1 --sync --healthcheck-seconds 100
```

## Modern checksum, identity, and event-hold replication

OpenStor replicates modern integrity and retention state without using legacy
wire aliases or unbounded metadata headers:

- **Authenticated transport:** advanced replication requests use
  `X-OpenStor-Source-*` headers and `x-openstor-force-delete`. Legacy
  `X-Minio-*` request headers are not accepted. Server internal
  `X-OpenStor-Internal-*` metadata is never emitted as HTTP request headers;
  checksum algorithm/type, event hold, source VersionId, and original upload
  identity travel only in bounded authenticated
  `X-OpenStor-Source-*` fields. Ordinary clients cannot set them, and
  authenticated destination mutations require `s3:ReplicateObject`, including
  multipart initiation, part upload, completion, copy, and the dedicated
  retention update.
- **Multipart checksum state:** checksum/part state is replicated through the
  destination multipart API using the original logical part boundaries. Each
  source part is read from the authoritative version, uploaded with its
  independently computed digest, and completion uses standard
  `CompleteMultipartUpload` XML containing every part digest. This keeps
  per-request state bounded (including states larger than 8 KiB) and supports
  the full 10,000-part contract. Source VersionId, original upload identity,
  and `X-OpenStor-Source-ETag` completion preservation prevent replication loops
  and preserve identity.
- **Large objects:** multipart objects above 5 TiB use the bounded multipart
  replication path even when they carry no legacy checksum state. SSE-S3/local
  encryption is supported; **SSE-C background replication is unsupported**
  because the server does not hold the customer key.
- **Verification and failure:** the destination verifies content, checksum
  algorithm/type/digest, part-state/upload-identity fingerprints, ETag, VersionId,
  MTime, logical size, metadata, and event-hold state before the source is
  marked `COMPLETED`. Any failure or cancellation leaves `PENDING`/`FAILED`,
  aborts stale destination multipart uploads, and never reports partial success.
- **Event-hold release:** event hold is replicated only when both source and
  destination buckets have Object Lock enabled. Releasing `ON -> OFF` on the
  source uses the dedicated authenticated retention update, not CopyObject
  metadata inheritance. The destination computes its own final date from
  destination time, stored duration, and existing high-water/explicit-minimum
  floors rather than copying stale source timestamps. Metadata-only replication
  compares event-hold and checksum state explicitly and repairs divergence.
- **Locking and snapshots:** transfers use an immutable source version snapshot
  and short final status/retention locks rather than holding the source
  `WriteLock` for the remote transfer. Replacing an unversioned or null object
  during transfer fails verification instead of marking the wrong bytes
  completed. Replication retries are idempotent and cancellation is explicit.

See [S3 API compatibility](/topics/s3-api-compatibility/),
[Object Lock and retention](/topics/retention/), and
[CLI and SDK](/topics/cli-sdk/) for the matching client behavior. SSE-KMS,
external KMS, and SSE-C background replication remain excluded.

## Explore Further
- [OpenStor Bucket Replication Design](/topics/design-replication/)
- [OpenStor Bucket Versioning Implementation](/topics/versioning/)
- [OpenStor Client Quickstart Guide](https://github.com/openstor/openstor-cli#readme)

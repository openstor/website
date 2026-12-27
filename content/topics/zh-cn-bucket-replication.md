+++
title = "存储桶复制指南"
description = "Bucket replication is designed to replicate selected objects in a bucket to a destination bucket. 存储桶复制功能可以把存储桶中选中的对象复制到目标存储桶。"
+++

Bucket replication is designed to replicate selected objects in a bucket to a destination bucket.
存储桶复制功能可以把存储桶中选中的对象复制到目标存储桶。

要想复制一个存储桶上的对象,到同一集群或者不同集群的目标站点上的目标存储桶中，首先要为源存储桶和目标存储桶启用[版本控制功能](/topics/zh-cn-bucket-versioning/)。最后，需要在源OpenStor服务器上配置目标站点和目标存储桶。

##  强调
- 和AWS S3不同，OpenStor的源存储桶和目标存储桶名字可以一样，可处理各种情况，例如*Splunk*，*Veeam*站点到站点*DR*。
- 与AWS S3不同，OpenStor纯天然支持跨源桶和目标桶的对象锁定保留。
- 比[AWS S3 Bucket Replication Config](https://docs.aws.amazon.com/AmazonS3/latest/dev/replication-add-config.html)实现更简单，像IAM Role, AccessControlTranslation, Metrics and SourceSelectionCriteria这些功能在OpenStor中不需要.

## 如何使用?
如下所示在源群集上创建复制目标：

```
openstor-cli admin bucket remote add myopenstor/srcbucket https://accessKey:secretKey@replica-endpoint:9000/destbucket --service replication --region us-east-1
Role ARN = 'arn:openstor:replication:us-east-1:c5be6b16-769d-432a-9ef1-4567081f3566:destbucket'
```

请注意，admin需要具有源集群上的*s3:GetReplicationConfigurationAction*权限。在目标上使用的凭据需要具有*s3:ReplicateObject*权限. 成功创建并授权后，将生成复制目标ARN。下面的命令列出了所有当前授权的复制目标：:

```
openstor-cli admin bucket remote ls myopenstor/srcbucket --service "replication"
Role ARN = 'arn:openstor:replication:us-east-1:c5be6b16-769d-432a-9ef1-4567081f3566:destbucket'
```

现在可以使用带有复制配置JSON文件，把复制配置添加到源存储桶。上面的角色ARN作为配置中的json元素传入。

```json
{
  "Role" :"arn:openstor:replication:us-east-1:c5be6b16-769d-432a-9ef1-4567081f3566:destbucket",
  "Rules": [
    {
      "Status": "Enabled",
      "Priority": 1,
      "DeleteMarkerReplication": { "Status": "Disabled" },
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

```
openstor-cli replicate add myopenstor/srcbucket/Tax --priority 1 --arn "arn:openstor:replication:us-east-1:c5be6b16-769d-432a-9ef1-4567081f3566:destbucket" --tags "Year=2019&Company=AcmeCorp" --storage-class "STANDARD"
Replication configuration applied successfully to myopenstor/srcbucket.
```

复制配置遵循[AWS S3规范](https://docs.aws.amazon.com/AmazonS3/latest/dev/replication-add-config.html). 现在，上传到源存储桶中符合复制条件的任何对象都将被OpenStor服务器自动复制到远程目标存储桶中。通过禁用配置中的特定规则或者删除复制配置，都可以随时禁用复制。


按照S3规范，当从源存储桶中删除一个对象后，副本不会被删除。

![delete](/docs-assets/zh_CN/bucket/replication/DELETE_bucket_replication.png)

当对象锁定与复制结合使用时，源桶和目标桶都需要启用对象锁定。同理，如果目标也支持加密，则服务器端将复制加密的对象。

复制状态可以在源和目标对象的元数据中看到。在源端，根据复制的结果是成功还是失败，`X-Amz-Replication-Status`会从`PENDING`变更为`COMPLETED`或者 `FAILED`状态。 在目标端，对象成功复制，`X-Amz-Replication-Status`会被设置为`REPLICA`状态。在定期的磁盘扫描周期中，任何复制失败都将自动重新尝试。

![put](/docs-assets/zh_CN/bucket/replication/PUT_bucket_replication.png)

![head](/docs-assets/zh_CN/bucket/replication/HEAD_bucket_replication.png)

## 现代校验和、身份与 event-hold 复制

- 高级复制请求使用 `X-OpenStor-Source-*` 与 `x-openstor-force-delete`，不接受旧
  `X-Minio-*` 请求头；服务端内部 `X-OpenStor-Internal-*` 元数据不会作为 HTTP 请求头
  发送。校验和算法/类型、event hold、源 VersionId 与原始上传身份仅通过有界认证字段
  传输；普通客户端无法设置，认证目标请求需要 `s3:ReplicateObject`。
- 分片校验和状态通过目标分片 API 按原始逻辑分片边界、目标计算并验证的分片摘要和
  标准完成 XML 复制；超过 5 TiB 的大分片对象即使没有旧校验和状态也使用该有界路径。
- 目标在源端标记 `COMPLETED` 前验证内容、校验和、分片/上传身份指纹、ETag、
  VersionId、MTime、逻辑大小、元数据与 event-hold 状态；失败或取消保持
  `PENDING`/`FAILED`，不会报告部分成功。
- Event hold 仅在源/目标均启用 Object Lock 时复制；`ON -> OFF` 释放通过专用认证
  保留更新复制，目标按目标时间、已存时长与已有下限重新计算最终日期，不复制过期源
  时间戳。元数据复制显式比较 event hold 与校验和状态。
- 后台复制 **不支持 SSE-C**（服务端不持有客户密钥）；支持 SSE-S3/本地加密。
  SSE-KMS、外部 KMS 与 SSE-C 后台复制均被排除。详见
  [S3 API 兼容性](/topics/zh-cn-s3-api-compatibility/)、
  [对象锁定指南](/topics/zh-cn-bucket-retention/)与
  [CLI 与 SDK](/topics/zh-cn-cli-sdk/)。

## 进一步探索
- [OpenStor存储桶版本控制实现](/topics/zh-cn-bucket-versioning/)
- [OpenStor客户端快速入门指南](https://github.com/openstor/openstor-cli#readme)

+++
title = "对象锁定指南"
description = "OpenStor服务器允许针对特定的对象一次写入，多次读取 (WORM),或者通过使用默认的对象锁定配置设置存储桶，该配置将默认的保留模式和保留期限应用于新写入的对象。这将使存储桶中的对象不可改变，也就是说，直到存储桶的对象锁定配置或对象保留中指定的时间到期后，才允许删除版本。"
+++

OpenStor服务器允许针对特定的对象一次写入，多次读取 (WORM),或者通过使用默认的对象锁定配置设置存储桶，该配置将默认的保留模式和保留期限应用于新写入的对象。这将使存储桶中的对象不可改变，也就是说，直到存储桶的对象锁定配置或对象保留中指定的时间到期后，才允许删除版本。

对象锁定要求在创建存储桶时启用锁定，而且还会自动在存储桶上启用版本控制。此外，可以在存储桶上配置默认保留期限和保留模式，以应用于该存储桶中创建的对象。

和保留期限无关，一个对象也可以被依法保留。依法保留的对象将一直有效（不可变），直到通过API调用删除依法保留为止。

## 开始使用

### 1. 前置条件

- 安装 OpenStor - [OpenStor快速入门指南](/topics/zh-cn/)
- 安装 `awscli` - [Installing AWS Command Line Interface](https://docs.aws.amazon.com/zh_cn/cli/latest/userguide/cli-chap-install.html)

### 2. 设置存储桶WORM配置

通过设置对象锁定配置可以启用存储桶的一次写入，多次读取 (WORM)模式。该默认配置只由新写入的对象继承，且仅在请求未携带任何 Object Lock 请求头时生效；它不会应用于存储桶中已存在的对象。下面的例子设置了`Governance`模式，并且`mybucket`里的所有新写入对象自创建时起，保留一天的时间。

```sh
$ awscli s3api put-object-lock-configuration --bucket mybucket --object-lock-configuration 'ObjectLockEnabled=\"Enabled\",Rule={DefaultRetention={Mode=\"GOVERNANCE\",Days=1}}'
```

### 设置对象锁定

PutObject API 可以通过`x-amz-object-lock-mode`和`x-amz-object-lock-retain-until-date`请求头设置每一个对象的保留模式和保留期限。这要比存储桶上设置的对象锁定配置优先级高。

```sh
aws s3api put-object --bucket testbucket --key lockme --object-lock-mode GOVERNANCE --object-lock-retain-until-date "2019-11-20"  --body /etc/issue
```

请参阅 https://docs.aws.amazon.com/zh_cn/AmazonS3/latest/dev/object-lock-overview.html 以获取有关对象锁定、governance bypass所需权限的AWS S3规范。

### 设置依法保留对象

PutObject API 可以通过 `x-amz-object-lock-legal-hold` 请求头设置依法保留.

```sh
aws s3api put-object --bucket testbucket --key legalhold --object-lock-legal-hold-status ON --body /etc/issue
```

请参阅 https://docs.aws.amazon.com/zh_cn/AmazonS3/latest/dev/object-lock-overview.html 以获取有关对象锁定、指定依法保留所需的权限。

## 概念
- 如果一个对象被依法保留,除非明确删除各个版本ID的依法保留，否则无法删除该对象。 DeleteObjectVersion() 会失败。
- 在 `Compliance` 模式中, 在各个版本ID的保留期限到期之前，任何人都无法删除对象。如果用户具有必需的governance bypass权限，则可以在`Compliance`模式下延长对象的保留期限。
- 一旦在一个存储桶上设置对象锁定设置后
  - 新写入的对象默认继承存储桶对象锁定配置的保留设置；请求携带任何 Object Lock 请求头时，整组桶默认值都不会被继承
  - 上传对象时可以选择是否设置保留头信息
  - 会对对象调用PutObjectRetention API
- 如果不需要系统时间来设置保留日期，则可以将*OPENSTOR_NTP_SERVER*环境变量设置为远程NTP server endpoint。
- **对象锁定功能仅在纠删码和分布式纠删码模式下可用**。

## Event hold（动态事件保留）

Event hold 在固定 `GOVERNANCE`/`COMPLIANCE` 保留与 legal hold 之外提供动态事件保留。
桶 `<DefaultRetention>` 支持仅 event hold 默认值（`Mode` 加
`<DefaultEventHold>`）、固定默认值或二者组合；对象 `<Retention>` 支持
`EventHold` 与 `EventHoldDuration`。请求头为
`x-amz-object-lock-event-hold: ON|OFF`、
`x-amz-object-lock-event-hold-duration-days` 与
`x-amz-object-lock-event-hold-duration-years`。任何 Object Lock 请求头都会抑制整个
桶默认值继承。

- `ON` 要求保留模式与恰好一个正时长：1–36,500 天或 1–100 年；显式日期不得早于
  计算下限。`OFF` 不接受新时长，用于释放活跃 ON 保留或设置显式固定日期。
- 权威状态以 JSON 持久化到 `X-OpenStor-Internal-s3-event-hold-v1`，包含模式、
  ON/OFF 状态、时长、可选显式最小日期、释放时间与高水位保留日期。ON 生效日期为
  `max(显式最小日期, 之前高水位, now + 时长)`；OFF 最终日期为
  `max(显式最小日期, 之前高水位, 释放时间 + 已存时长)`。缩短时长不会让高水位倒退，
  读取无副作用。
- 删除/覆盖路径（含批量删除与生命周期过期）强制执行 event hold；Governance 可经
  授权绕过，Compliance 不可绕过；legal hold 独立生效。
- 策略键 `s3:object-lock-event-hold`（`ON|OFF`）与
  `s3:object-lock-event-hold-duration-days` 评估请求值；1 年按 365 天换算。
- 复制通过认证复制字段传递 event hold，目标必须启用 Object Lock；源端释放通过专用
  保留更新复制，目标按目标时间、已存时长与已有下限重新计算最终日期，而非复制过期
  源时间戳。SSE-C 后台复制仍不支持。详见
  [S3 API 兼容性](/topics/zh-cn-s3-api-compatibility/)、
  [存储桶复制](/topics/zh-cn-bucket-replication/)与
  [CLI 与 SDK](/topics/zh-cn-cli-sdk/)。

## 进一步探索

- [使用`openstor-cli`](https://github.com/openstor/openstor-cli#readme)
- [使用`aws-cli`](/topics/zh-cn/)
- [使用`s3cmd`](/topics/zh-cn/)
- [使用`openstor-go`](https://github.com/openstor/openstor-sdk#readme)
- [OpenStor文档](https://docs.min.io/cn)

+++
title = "存储桶版本控制设计指南"
description = "xl.meta 是 OpenStor 用于支持兼容 AWS S3 版本控制的全新自描述后端格式。该文件是静态存储中每个对象版本的事实来源。"
+++

## `xl.meta` 说明

`xl.meta` 是 OpenStor 用于支持兼容 AWS S3 版本控制的全新自描述后端格式。该文件是静态存储中每个 `version`（版本）的事实来源。`xl.meta` 是一个由定义明确的数据结构序列化而成的 msgpack 文件。要理解 `xl.meta`，可以从以下几个方面入手：

`xl.meta` 的前 8 个字节是一个 XL 头部（header），用于描述当前格式及其格式版本，使反序列化器能够自动选用正确的数据结构来解析流中的后续内容。

当前定义如下：

```go
var (
        // XL header specifies the format
        // one extra byte left for future use
        xlHeader = [4]byte{'X', 'L', '2', ' '}

        // XLv2 version 1 specifies the current
        // version of the XLv2 format, 3 extra bytes
        // left for future use.
        xlVersionV1 = [4]byte{'1', ' ', ' ', ' '}
)
```

校验头部之后，即进入 `xl.meta` 格式的实际数据结构。`xl.meta` 包含三种对象条目类型，用于标明所存储版本对象的类型：

- `ObjectType`（默认类型）
- `LegacyObjectType`（保留现有部署以及较旧的 `xl.json` 格式）
- `DeleteMarker`（一个 `versionId`，用于记录 DELETE 序列，主要为了兼容 AWS 规范）

下面是一个 msgpack-JSON 格式的 `xl.meta` 示例，你可以使用 [xl-meta.go](/docs-assets/bucket/versioning/xl-meta.go) 程序调试 `xl.meta` 中的内容：

```json
{
  "Versions": [
    {
      "Type": 1,
      "V2Obj": {
        "ID": "KWUs8S+8RZq4Vp5TWy6KFg==",
        "DDir": "X3pDAFu8Rjyft7QD6t7W5g==",
        "EcAlgo": 1,
        "EcM": 2,
        "EcN": 2,
        "EcBSize": 10485760,
        "EcIndex": 3,
        "EcDist": [
          3,
          4,
          1,
          2
        ],
        "CSumAlgo": 1,
        "PartNums": [
          1
        ],
        "PartETags": [
          ""
        ],
        "PartSizes": [
          314
        ],
        "PartASizes": [
          282
        ],
        "Size": 314,
        "MTime": 1591820730,
        "MetaSys": {
          "X-OpenStor-Internal-Server-Side-Encryption-S3-Kms-Key-Id": "bXktbWluaW8ta2V5",
          "X-OpenStor-Internal-Server-Side-Encryption-S3-Kms-Sealed-Key": "ZXlKaFpXRmtJam9pUVVWVExUSTFOaTFIUTAwdFNFMUJReTFUU0VFdE1qVTJJaXdpYVhZaU9pSkJMMVZzZFVnelZYVjZSR2N6UkhGWUwycEViRmRCUFQwaUxDSnViMjVqWlNJNklpdE9lbkJXVWtseFlWSlNVa2t2UVhNaUxDSmllWFJsY3lJNklrNDBabVZsZG5WU1NWVnRLMFoyUWpBMVlYTk9aMU41YVhoU1RrNUpkMDlhTkdKa2RuaGpLMjFuVDNnMFFYbFJhbE15V0hkU1pEZzNRMk54ZUN0SFFuSWlmUT09",
          "X-OpenStor-Internal-Server-Side-Encryption-Seal-Algorithm": "REFSRXYyLUhNQUMtU0hBMjU2",
          "X-OpenStor-Internal-Server-Side-Encryption-Iv": "bW5YRDhRUGczMVhkc2pJT1V1UVlnbWJBcndIQVhpTUN1dnVBS0QwNUVpaz0=",
          "X-OpenStor-Internal-Server-Side-Encryption-S3-Sealed-Key": "SUFBZkFPeUo5ZHVVSEkxYXFLU0NSRkJTTnM0QkVJNk9JWU1QcFVTSXFhK2dHVThXeE9oSHJCZWwwdnRvTldUNE8zS1BtcWluR0cydmlNNFRWa0N0Mmc9PQ=="
        },
        "MetaUsr": {
          "content-type": "application/octet-stream",
          "etag": "20000f00f58c508b40720270929bd90e9f07b9bd78fb605e5432a67635fc34722e4fc53b1d5fab9ff8400eb9ded4fba2"
        }
      }
    }
  ]
}
```

+++
title = "AssumeRole"
description = "返回一组可用于访问 OpenStor 资源的临时安全凭据。AssumeRole 需要提供 OpenStor 中已有用户的授权凭据。"
+++

**目录**

- [简介](#introduction)
- [API 请求参数](#api-request-parameters)
    - [Version](#version)
    - [AUTHPARAMS](#authparams)
    - [DurationSeconds](#durationseconds)
    - [Policy](#policy)
    - [响应元素](#response-elements)
    - [错误](#errors)
- [示例 `POST` 请求](#sample-post-request)
- [示例响应](#sample-response)
- [使用 AssumeRole API](#using-assumerole-api)
- [延伸阅读](#explore-further)

<!-- markdown-toc end -->

## 简介 {#introduction}

返回一组可用于访问 OpenStor 资源的临时安全凭据。AssumeRole 需要提供 OpenStor 中已有用户的授权凭据。该 API 的优势包括：

- 能够可靠地使用各 SDK 提供的 S3 分段上传 API 功能，而无需为分段上传 API 中的每个 URL 手动生成预签名。自行实现客户端 SDK 中已内置的各类容错场景非常繁琐，且通用客户端 SDK 不支持配合预签名 URL 进行分段上传。
- 能够便捷地获取用于向某个前缀上传的临时凭据，使客户端可以使用该会话上传整个文件夹。服务端应用无需为每个文件单独生成并提供预签名 URL，客户端持有会话后即可自行完成上传。

该 API 返回的临时安全凭据由访问密钥（access key）、秘密密钥（secret key）和安全令牌（security token）组成。应用程序可以使用这些临时凭据对 OpenStor API 操作调用进行签名。应用于这些临时凭据的策略继承自所使用的 OpenStor 用户凭据，可选的内联会话策略会通过交集进一步限制结果。默认情况下，AssumeRole 创建的临时安全凭据有效期为 3600 秒。可使用可选参数 `DurationSeconds` 请求 900 秒（15 分钟）至 43200 秒（12 小时）的有效期；超出范围的值会以类型化错误拒绝，绝不会被隐式截断。root 与原生 IAM 调用方使用同一有效期规则；root 派生的所有者会话还会执行显式所有者能力与内联策略求交。临时凭据与服务账号凭据不能继续签发临时凭据。

## API 请求参数 {#api-request-parameters}
### Version {#version}
指示 STS（安全令牌服务）API 的版本信息，唯一支持的值为 `'2011-06-15'`。出于兼容性考虑，该值沿用自 AWS STS API 文档。

| 参数       | 值       |
| :--        | :--      |
| *类型*     | *String* |
| *是否必需* | *是*     |

### AUTHPARAMS {#authparams}
指示 STS API 的授权信息。如果您熟悉 AWS Signature V4 Authorization 请求头，此 STS API 支持[此处](https://docs.aws.amazon.com/general/latest/gr/signature-version-4.html)所述的 Signature V4 授权方式。

### DurationSeconds {#durationseconds}
有效期时长（单位：秒）。取值范围为 900 秒（15 分钟）至 43200 秒（12 小时）。超出范围的值会以类型化错误失败；不存在隐式截断，也不提供通用七天例外。默认值为 3600 秒。

| 参数       | 值                             |
| :--        | :--                            |
| *类型*     | *Integer*                      |
| *有效范围* | *最小值 900，最大值 43200。*  |
| *是否必需* | *否*                           |

### Policy {#policy}
JSON 格式的 IAM 策略，用作内联会话策略。该参数为可选项。向此操作传入策略会返回新的临时凭据，最终会话的权限是预置策略名称与此处所设策略的交集。您不能使用此策略授予超出所扮演预置策略名称所允许范围的更多权限。

| 参数       | 值                           |
| :--        | :--                          |
| *类型*     | *String*                     |
| *有效范围* | *最小长度 1，最大长度 2048。* |
| *是否必需* | *否*                         |

### 响应元素 {#response-elements}
此 API 的 XML 响应格式与 [AWS STS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html#API_AssumeRole_ResponseElements) 类似。

### 错误 {#errors}
此 API 的 XML 错误响应格式与 [AWS STS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html#API_AssumeRole_Errors) 类似。

## 示例 `POST` 请求 {#sample-post-request}
```
http://openstor:9000/?Action=AssumeRole&DurationSeconds=3600&Version=2011-06-15&Policy={"Version":"2012-10-17","Statement":[{"Sid":"Stmt1","Effect":"Allow","Action":"s3:*","Resource":"arn:aws:s3:::*"}]}&AUTHPARAMS
```

## 示例响应 {#sample-response}
```
<?xml version="1.0" encoding="UTF-8"?>
<AssumeRoleResponse xmlns="https://sts.amazonaws.com/doc/2011-06-15/">
  <AssumeRoleResult>
    <AssumedRoleUser>
      <Arn/>
      <AssumeRoleId/>
    </AssumedRoleUser>
    <Credentials>
      <AccessKeyId>Y4RJU1RNFGK48LGO9I2S</AccessKeyId>
      <SecretAccessKey>sYLRKS1Z7hSjluf6gEbb9066hnx315wHTiACPAjg</SecretAccessKey>
      <Expiration>2019-08-08T20:26:12Z</Expiration>
      <SessionToken>eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3NLZXkiOiJZNFJKVTFSTkZHSzQ4TEdPOUkyUyIsImF1ZCI6IlBvRWdYUDZ1Vk80NUlzRU5SbmdEWGo1QXU1WWEiLCJhenAiOiJQb0VnWFA2dVZPNDVJc0VOUm5nRFhqNUF1NVlhIiwiZXhwIjoxNTQxODExMDcxLCJpYXQiOjE1NDE4MDc0NzEsImlzcyI6Imh0dHBzOi8vbG9jYWxob3N0Ojk0NDMvb2F1dGgyL3Rva2VuIiwianRpIjoiYTBiMjc2MjktZWUxYS00M2JmLTg3MzktZjMzNzRhNGNkYmMwIn0.ewHqKVFTaP-j_kgZrcOEKroNUjk10GEp8bqQjxBbYVovV0nHO985VnRESFbcT6XMDDKHZiWqN2vi_ETX_u3Q-w</SessionToken>
    </Credentials>
  </AssumeRoleResult>
  <ResponseMetadata>
    <RequestId>c6104cbe-af31-11e0-8154-cbc7ccf896c7</RequestId>
  </ResponseMetadata>
</AssumeRoleResponse>
```

## 使用 AssumeRole API {#using-assumerole-api}
```
$ export OPENSTOR_ROOT_USER=openstor
$ export OPENSTOR_ROOT_PASSWORD=openstor123
$ openstor server ~/test
```

请按照[此处](/topics/zh-cn-multi-user/)的多用户指南创建新用户。

使用示例进行测试
> 请使用前序步骤中创建的相同用户名和密码。

```
[foobar]
region = us-east-1
aws_access_key_id = foobar
aws_secret_access_key = foo12345
```

> 注意：在以下命令中，`--role-arn` 和 `--role-session-name` 对 OpenStor 无实际含义，可设置为任意满足命令行要求的值。

```
$ aws --profile foobar --endpoint-url http://localhost:9000 sts assume-role --policy '{"Version":"2012-10-17","Statement":[{"Sid":"Stmt1","Effect":"Allow","Action":"s3:*","Resource":"arn:aws:s3:::*"}]}' --role-arn arn:xxx:xxx:xxx:xxxx --role-session-name anything
{
    "AssumedRoleUser": {
        "Arn": ""
    },
    "Credentials": {
        "SecretAccessKey": "xbnWUoNKgFxi+uv3RI9UgqP3tULQMdI+Hj+4psd4",
        "SessionToken": "eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3NLZXkiOiJLOURUSU1VVlpYRVhKTDNBVFVPWSIsImV4cCI6MzYwMDAwMDAwMDAwMCwicG9saWN5IjoidGVzdCJ9.PetK5wWUcnCJkMYv6TEs7HqlA4x_vViykQ8b2T_6hapFGJTO34sfTwqBnHF6lAiWxRoZXco11B0R7y58WAsrQw",
        "Expiration": "2019-02-20T19:56:59-08:00",
        "AccessKeyId": "K9DTIMUVZXEXJL3ATUOY"
    }
}
```

## 延伸阅读 {#explore-further}
- [OpenStor 管理完整指南](https://github.com/openstor/openstor-cli/blob/main/docs/administration.md)
- [OpenStor 文档](/topics/zh-cn/)

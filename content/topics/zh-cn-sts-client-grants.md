+++
title = "AssumeRoleWithClientGrants"
description = "为通过身份提供商提供的客户端凭证授权完成身份验证的应用程序或客户端返回一组临时安全凭据。"
+++

**目录**

- [简介](#introduction)
- [API 请求参数](#api-request-parameters)
    - [Token](#token)
    - [Version](#version)
    - [DurationSeconds](#durationseconds)
    - [Policy](#policy)
    - [响应元素](#response-elements)
    - [错误](#errors)
- [示例 `POST` 请求](#sample-post-request)
- [示例响应](#sample-response)
- [使用 ClientGrants API](#using-clientgrants-api)
- [延伸阅读](#explore-further)

## 简介 {#introduction}

为通过身份提供商提供的客户端凭证授权（client credential grants）完成身份验证的应用程序或客户端返回一组临时安全凭据。示例身份提供商包括 KeyCloak、Okta 等。

调用 AssumeRoleWithClientGrants 无需使用 OpenStor 默认凭据。因此，可以分发无需内置 OpenStor 默认凭据即可请求临时安全凭据的客户端应用，调用方身份改由来自身份提供商的 JWT 访问令牌进行验证。该 API 返回的临时安全凭据由访问密钥（access key）、秘密密钥（secret key）和安全令牌（security token）组成。应用程序可以使用这些临时凭据对 OpenStor API 操作调用进行签名。

默认情况下，由 AssumeRoleWithClientGrants 创建的临时安全凭据有效期为 1 小时；您也可以使用可选参数 `DurationSeconds` 指定凭据的有效期，取值范围为 900 秒（15 分钟）至最长会话时长 7 天。

## API 请求参数 {#api-request-parameters}
### Token {#token}
由身份提供商签发的 OAuth 2.0 访问令牌。在发起 AssumeRoleWithClientGrants 调用之前，应用程序必须先通过客户端凭证授权完成认证以获取此令牌。

| 参数       | 值                           |
| :--        | :--                          |
| *类型*     | *String*                     |
| *长度限制* | *最小长度 4，最大长度 2048。* |
| *是否必需* | *是*                         |

### Version {#version}
指示 STS（安全令牌服务）API 的版本信息，唯一支持的值为 `'2011-06-15'`。出于兼容性考虑，该值沿用自 AWS STS API 文档。

| 参数       | 值       |
| :--        | :--      |
| *类型*     | *String* |
| *是否必需* | *是*     |

### DurationSeconds {#durationseconds}
有效期时长（单位：秒）。取值范围为 900 秒（15 分钟）至 7 天。如果该值高于此上限，操作将会失败。默认值为 3600 秒。如果未指定 *DurationSeconds*，则过期秒数从 *Token* 中获取。

| 参数       | 值                             |
| :--        | :--                            |
| *类型*     | *Integer*                      |
| *有效范围* | *最小值 900，最大值 604800。*  |
| *是否必需* | *否*                           |

### Policy {#policy}
JSON 格式的 IAM 策略，用作内联会话策略。该参数为可选项。向此操作传入策略会返回新的临时凭据，最终会话的权限是预置策略名称与此处所设策略的交集。您不能使用此策略授予超出所扮演预置策略名称所允许范围的更多权限。

| 参数       | 值                           |
| :--        | :--                          |
| *类型*     | *String*                     |
| *有效范围* | *最小长度 1，最大长度 2048。* |
| *是否必需* | *否*                         |

### 响应元素 {#response-elements}
此 API 的 XML 响应格式与 [AWS STS AssumeRoleWithWebIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html#API_AssumeRoleWithWebIdentity_ResponseElements) 类似。

### 错误 {#errors}
此 API 的 XML 错误响应格式与 [AWS STS AssumeRoleWithWebIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html#API_AssumeRoleWithWebIdentity_Errors) 类似。

## 示例 `POST` 请求 {#sample-post-request}
```
http://openstor.cluster:9000?Action=AssumeRoleWithClientGrants&DurationSeconds=3600&Token=eyJ4NXQiOiJOVEF4Wm1NeE5ETXlaRGczTVRVMVpHTTBNekV6T0RKaFpXSTRORE5sWkRVMU9HRmtOakZpTVEiLCJraWQiOiJOVEF4Wm1NeE5ETXlaRGczTVRVMVpHTTBNekV6T0RKaFpXSTRORE5sWkRVMU9HRmtOakZpTVEiLCJhbGciOiJSUzI1NiJ9.eyJhdWQiOiJQb0VnWFA2dVZPNDVJc0VOUm5nRFhqNUF1NVlhIiwiYXpwIjoiUG9FZ1hQNnVWTzQ1SXNFTlJuZ0RYajVBdTVZYSIsImlzcyI6Imh0dHBzOlwvXC9sb2NhbGhvc3Q6OTQ0M1wvb2F1dGgyXC90b2tlbiIsImV4cCI6MTU0MTgwOTU4MiwiaWF0IjoxNTQxODA1OTgyLCJqdGkiOiI2Y2YyMGIwZS1lNGZmLTQzZmQtYTdiYS1kYTc3YTE3YzM2MzYifQ.Jm29jPliRvrK6Os34nSK3rhzIYLFjE__zdVGNng3uGKXGKzP3We_i6NPnhA0szJXMOKglXzUF1UgSz8MctbaxFS8XDusQPVe4LkB_45hwBm6TmBxzui911nt-1RbBLN_jZIlvl2lPrbTUH5hSn9kEkph6seWanTNQpz9tNEoVa6R_OX3kpJqxe8tLQUWw453A1JTwFNhdHa6-f1K8_Q_eEZ_4gOYINQ9t_fhTibdbkXZkJQFLop-Jwoybi9s4nwQU_dATocgcufq5eCeNItQeleT-23lGxIz0X7CiJrJynYLdd-ER0F77SumqEb5iCxhxuf4H7dovwd1kAmyKzLxpw&Version=2011-06-15
```

## 示例响应 {#sample-response}
```
<?xml version="1.0" encoding="UTF-8"?>
<AssumeRoleWithClientGrantsResponse xmlns="https://sts.amazonaws.com/doc/2011-06-15/">
  <AssumeRoleWithClientGrantsResult>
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
  </AssumeRoleWithClientGrantsResult>
  <ResponseMetadata/>
</AssumeRoleWithClientGrantsResponse>
```

## 使用 ClientGrants API {#using-clientgrants-api}
```
export OPENSTOR_ROOT_USER=openstor
export OPENSTOR_ROOT_PASSWORD=openstor123
export OPENSTOR_IDENTITY_OPENID_CONFIG_URL=http://localhost:8080/auth/realms/demo/.well-known/openid-configuration
export OPENSTOR_IDENTITY_OPENID_CLIENT_ID="843351d4-1080-11ea-aa20-271ecba3924a"
openstor server /mnt/export
```

使用示例进行测试
> 获取客户端 ID 和密钥请参阅 [Keycloak 配置文档](/topics/zh-cn-sts-keycloak/)。

```
$ go run client-grants.go -cid PoEgXP6uVO45IsENRngDXj5Au5Ya -csec eKsw6z8CtOJVBtrOWvhRWL4TUCga

##### Credentials
{
	"accessKey": "NUIBORZYTV2HG2BMRSXR",
	"secretKey": "qQlP5O7CFPc5m5IXf1vYhuVTFj7BRVJqh0FqZ86S",
	"expiration": "2018-08-21T17:10:29-07:00",
	"sessionToken": "eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3NLZXkiOiJOVUlCT1JaWVRWMkhHMkJNUlNYUiIsImF1ZCI6IlBvRWdYUDZ1Vk80NUlzRU5SbmdEWGo1QXU1WWEiLCJhenAiOiJQb0VnWFA2dVZPNDVJc0VOUm5nRFhqNUF1NVlhIiwiZXhwIjoxNTM0ODk2NjI5LCJpYXQiOjE1MzQ4OTMwMjksImlzcyI6Imh0dHBzOi8vbG9jYWxob3N0Ojk0NDMvb2F1dGgyL3Rva2VuIiwianRpIjoiNjY2OTZjZTctN2U1Ny00ZjU5LWI0MWQtM2E1YTMzZGZiNjA4In0.eJONnVaSVHypiXKEARSMnSKgr-2mlC2Sr4fEGJitLcJF_at3LeNdTHv0_oHsv6ZZA3zueVGgFlVXMlREgr9LXA"
}
```

## 延伸阅读 {#explore-further}
- [OpenStor 管理完整指南](https://github.com/openstor/openstor-cli/blob/main/docs/administration.md)
- [OpenStor 文档](/topics/zh-cn/)

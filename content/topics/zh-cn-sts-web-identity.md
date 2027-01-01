+++
title = "AssumeRoleWithWebIdentity"
description = "调用 AssumeRoleWithWebIdentity 无需使用 OpenStor 默认凭据，应用可通过 Web 身份提供商颁发的 JWT 访问令牌请求临时凭据来访问 OpenStor API。"
+++

**目录**

- [简介](#introduction)
- [API 请求参数](#api-request-parameters)
    - [WebIdentityToken](#webidentitytoken)
    - [Version](#version)
    - [DurationSeconds](#durationseconds)
    - [Policy](#policy)
    - [响应元素](#response-elements)
    - [错误](#errors)
- [示例 `POST` 请求](#sample-post-request)
- [示例响应](#sample-response)
- [使用 WebIdentity API](#using-webidentity-api)
- [授权流程](#authorization-flow)
- [使用内嵌 OpenStor Console OIDC 进行浏览器访问](#browser-access-with-embedded-openstor-console-oidc)
- [进一步探索](#explore-further)

## 简介 {#introduction}

调用 AssumeRoleWithWebIdentity 无需使用 OpenStor 默认凭据。因此，你可以分发无需内置 OpenStor 默认凭据的应用（例如移动端应用），由应用按需请求临时凭据。调用方的身份通过来自 Web 身份提供商的 JWT 访问令牌进行验证。该 API 返回的临时安全凭据包含访问密钥（access key）、私有密钥（secret key）和安全令牌（security token）。应用可以使用这些临时凭据对 OpenStor API 操作请求进行签名。

默认情况下，AssumeRoleWithWebIdentity 创建的临时凭据有效期为 3600 秒。你可以通过可选参数 `DurationSeconds` 请求 900 秒（15 分钟）至 43200 秒（12 小时）的有效期；服务端对直连调用方与浏览器流程强制相同上限，超出范围的值会以类型化错误拒绝而不会截断。省略有效期时使用 3600 秒，而不是 ID token 的剩余有效期。issuer/audience 校验与其他浏览器及直连 WebIdentity 路径一致；仅通过共享 JWKS 的有效签名不足。

## API 请求参数 {#api-request-parameters}

### WebIdentityToken {#webidentitytoken}

由 Web 身份提供商颁发的 OAuth 2.0 访问令牌。在调用 `AssumeRoleWithWebIdentity` 之前，应用必须先通过 Web 身份提供商对当前使用该应用的用户完成身份认证并获取此令牌。

| 参数 | 值 |
| :-- | :-- |
| *类型* | *String* |
| *长度限制* | *最小长度为 4，最大长度为 2048。* |
| *是否必需* | *是* |

### Version {#version}

指定 STS（安全令牌服务）API 版本信息，唯一支持的值为 `'2011-06-15'`。该值沿用自 AWS STS API 文档，以保持兼容性。

| 参数 | 值 |
| :-- | :-- |
| *类型* | *String* |
| *是否必需* | *是* |

### DurationSeconds {#durationseconds}

凭据有效期，单位为秒。取值范围为 900 秒（15 分钟）至 43200 秒（12 小时）。超出范围的值会以类型化错误失败；不存在通用七天例外。默认值为 3600 秒，省略 *DurationSeconds* 时也为 3600 秒，ID token 的剩余有效期不会提高默认值。

| 参数 | 值 |
| :-- | :-- |
| *类型* | *Integer* |
| *有效范围* | *最小值为 900，最大值为 43200。* |
| *是否必需* | *否* |

### Policy {#policy}

用作内联会话策略（inline session policy）的 JSON 格式 IAM 策略。此参数为可选参数。向该操作传入策略将返回新的临时凭据，最终会话的权限为预定义策略（canned policy）名称与此处所设策略的交集。你不能通过此策略授予超出所扮演预定义策略所允许范围的更高权限。

| 参数 | 值 |
| :-- | :-- |
| *类型* | *String* |
| *有效范围* | *最小长度为 1，最大长度为 2048。* |
| *是否必需* | *否* |

### 响应元素 {#response-elements}

此 API 的 XML 响应格式与 [AWS STS AssumeRoleWithWebIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html#API_AssumeRoleWithWebIdentity_ResponseElements) 类似。

### 错误 {#errors}

此 API 的 XML 错误响应格式与 [AWS STS AssumeRoleWithWebIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html#API_AssumeRoleWithWebIdentity_Errors) 类似。

## 示例 `POST` 请求 {#sample-post-request}

```
http://openstor.cluster:9000?Action=AssumeRoleWithWebIdentity&DurationSeconds=3600&WebIdentityToken=eyJ4NXQiOiJOVEF4Wm1NeE5ETXlaRGczTVRVMVpHTTBNekV6T0RKaFpXSTRORE5sWkRVMU9HRmtOakZpTVEiLCJraWQiOiJOVEF4Wm1NeE5ETXlaRGczTVRVMVpHTTBNekV6T0RKaFpXSTRORE5sWkRVMU9HRmtOakZpTVEiLCJhbGciOiJSUzI1NiJ9.eyJhdWQiOiJQb0VnWFA2dVZPNDVJc0VOUm5nRFhqNUF1NVlhIiwiYXpwIjoiUG9FZ1hQNnVWTzQ1SXNFTlJuZ0RYajVBdTVZYSIsImlzcyI6Imh0dHBzOlwvXC9sb2NhbGhvc3Q6OTQ0M1wvb2F1dGgyXC90b2tlbiIsImV4cCI6MTU0MTgwOTU4MiwiaWF0IjoxNTQxODA1OTgyLCJqdGkiOiI2Y2YyMGIwZS1lNGZmLTQzZmQtYTdiYS1kYTc3YTE3YzM2MzYifQ.Jm29jPliRvrK6Os34nSK3rhzIYLFjE__zdVGNng3uGKXGKzP3We_i6NPnhA0szJXMOKglXzUF1UgSz8MctbaxFS8XDusQPVe4LkB_45hwBm6TmBxzui911nt-1RbBLN_jZIlvl2lPrbTUH5hSn9kEkph6seWanTNQpz9tNEoVa6R_OX3kpJqxe8tLQUWw453A1JTwFNhdHa6-f1K8_Q_eEZ_4gOYINQ9t_fhTibdbkXZkJQFLop-Jwoybi9s4nwQU_dATocgcufq5eCeNItQeleT-23lGxIz0X7CiJrJynYLdd-ER0F77SumqEb5iCxhxuf4H7dovwd1kAmyKzLxpw&Version=2011-06-15
```

## 示例响应 {#sample-response}

```
<?xml version="1.0" encoding="UTF-8"?>
<AssumeRoleWithWebIdentityResponse xmlns="https://sts.amazonaws.com/doc/2011-06-15/">
  <AssumeRoleWithWebIdentityResult>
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
  </AssumeRoleWithWebIdentityResult>
  <ResponseMetadata/>
</AssumeRoleWithWebIdentityResponse>
```

## 使用 WebIdentity API {#using-webidentity-api}

```
export OPENSTOR_ROOT_USER=openstor
export OPENSTOR_ROOT_PASSWORD=openstor123
export OPENSTOR_IDENTITY_OPENID_CONFIG_URL=https://accounts.google.com/.well-known/openid-configuration
export OPENSTOR_IDENTITY_OPENID_CLIENT_ID="843351d4-1080-11ea-aa20-271ecba3924a"
# Optional: Allow to specify the requested OpenID scopes (OpenID only requires the `openid` scope)
#export OPENSTOR_IDENTITY_OPENID_SCOPES="openid,profile,email"
openstor server --address "127.0.0.1:9000" --console-address "127.0.0.1:9001" /mnt/export
```

或使用 `openstor-cli` 查看配置：

```
openstor-cli admin config get myopenstor identity_openid
identity_openid config_url=https://accounts.google.com/.well-known/openid-configuration client_id=843351d4-1080-11ea-aa20-271ecba3924a
```

使用示例进行测试：

> 访问 [Google Developer Console](https://console.cloud.google.com)，在 Project -> APIs -> Credentials 下获取你的 OAuth2 客户端凭据，并将 `http://localhost:8080/oauth2/callback` 添加为有效的 OAuth2 Redirect URL。

```
$ go run web-identity.go -cid 204367807228-ok7601k6gj1pgge7m09h7d79co8p35xx.apps.googleusercontent.com -csec XsT_PgPdT1nO9DD45rMLJw7G
2018/12/26 17:49:36 listening on http://localhost:8080/
```

> 注意：为确保获得合理的测试结果，请确认所扮演的用户至少具备列出所有存储桶的权限/策略。该策略示例如下：

```
{
  "version": "2012-10-17",
  "statement": [
    {
      "effect": "Allow",
      "action": [
        "s3:ListAllMyBuckets"
      ],
      "resource": [
        "arn:aws:s3:::*"
      ]
    }
  ]
}
```

## 授权流程 {#authorization-flow}

- 访问 `http://localhost:8080`，登录流程会将用户重定向到 Google OAuth2 授权 URL 以获取权限授予。
- 重定向 URI（回调处理程序）接收 OAuth2 回调，校验 `state` 参数，并获取令牌。
- 回调处理程序使用该访问令牌进一步请求 Google OAuth2 Token URL，以获取 JWT `id_token`。
- 获取后，将 JWT `id_token` 发送至 STS 端点（即 OpenStor）以换取临时凭据。
- 成功获取后，临时凭据将显示在浏览器中。

## 使用内嵌 OpenStor Console OIDC 进行浏览器访问 {#browser-access-with-embedded-openstor-console-oidc}

服务端在可选 `--console-address` 管理监听器上提供一套原生 OIDC 浏览器流程，不存在独立浏览器服务。通过 `identity_openid` 配置提供商，将 `OPENSTOR_CONSOLE_PUBLIC_URL` 设为固定的 Console/Admin 公共源，将 `OPENSTOR_CONSOLE_S3_PUBLIC_URL` 设为浏览器可达的 S3/STS 源，并将 `<OPENSTOR_CONSOLE_PUBLIC_URL>/openstor/console/api/oidc/callback` 注册到身份提供商。若提供商支持 OIDC Back-Channel Logout 1.0，还应注册 `<OPENSTOR_CONSOLE_PUBLIC_URL>/openstor/console/api/oidc/backchannel-logout/{provider}`。每个浏览器会话均使用对应用户自身的短期 STS 凭据与服务端策略，不共用管理员身份。

服务端的 STS 端点仍然需要 OpenID 配置。请使用具备管理授权的 OpenStor CLI 别名（其独立的 `--admin-url` 指向 `--console-address` 管理监听器，使用私有 CA 时分别设置 `--ca`/`--admin-ca` 或 `caFile`/`adminCAFile`，详见 [CLI 端点 TLS 指南](/topics/zh-cn-cli-sdk/#cli-endpoint-ca)）进行配置，并在应用配置后重启 OpenStor：

```
openstor-cli admin config set myopenstor identity_openid config_url="<CONFIG_URL>" client_id="<client_identifier>"
```

```
openstor-cli admin service restart myopenstor
```

Keycloak 的示例 URL 如下：

`config_url` - `http://localhost:8080/auth/realms/demo/.well-known/openid-configuration`

身份提供商返回的 JWT 令牌必须包含用于策略的自定义声明（claim），这是在 OpenStor 中创建 STS 用户所必需的。该自定义声明（claim）的名称可以是 `policy` 或 `<NAMESPACE_PREFIX>policy`。如果没有命名空间前缀，则可以忽略 `claim_prefix`。例如，如果自定义声明（claim）名称为 `https://min.io/policy`，则应将 `claim_prefix` 设置为 `https://min.io/`。

浏览器流程使用授权码与 PKCE S256、state、nonce、精确重定向匹配以及一次性限时事务。服务端交换授权码、验证 ID token，并通过 fragment 一次性返回临时凭据集，浏览器立即使用 `history.replaceState` 移除该片段。原始 ID/refresh token 与客户端密钥绝不进入浏览器存储。前文示例应用与 STS API 流程独立于 Console 浏览器流程；切勿将示例应用回调 URL 用作 Console 回调。

## 进一步探索 {#explore-further}

- [OpenStor 管理完整指南](https://github.com/openstor/openstor-cli/blob/main/docs/administration.md)
- [OpenStor 文档](/topics/zh-cn/)

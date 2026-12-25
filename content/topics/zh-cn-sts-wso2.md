+++
title = "WSO2 快速入门指南"
description = "WSO2 是一款基于 Apache Software License 2.0 发布的开源身份服务器，本文档介绍如何配置 WSO2 作为 OpenStor 服务端 STS API 的身份提供商。"
+++

WSO2 是一款基于 Apache Software License 2.0 发布的开源身份服务器（Identity Server）。本文档介绍如何配置 WSO2 作为 OpenStor 服务端 STS（安全令牌服务）API 的身份提供商。

## 快速开始

### 1. 前提条件

- 已安装 Java 1.8 及以上版本，且 `JAVA_HOME` 指向 Java 1.8 安装目录。
- 按照 WSO2 的[安装指南](https://docs.wso2.com/display/IS540/Installation+Guide)下载并安装 WSO2。

### 2. 配置 WSO2

WSO2 启动并运行后，需将其配置为生成自包含访问令牌（Self-contained access token）。在 OAuth 2.0 规范中，提供访问令牌主要有两种方式：

1. 访问令牌是一个难以猜测的标识符。例如，一段足够长度的随机生成字符串，受保护资源的服务器可凭此标识符查询关联的授权信息。
2. 访问令牌以可验证的方式自身包含授权信息。例如，将授权信息连同签名一起编码到令牌中。

WSO2 默认以第一种方式生成令牌，但若要与 OpenStor 配合使用，必须将其配置为颁发 JWT 令牌。

### 3. 生成自包含访问令牌

默认情况下，WSO2 Identity Server 颁发 UUID 作为访问令牌（即上述第一种类型）。不过，也可以将其配置为颁发自包含访问令牌（JWT，即上述第二种类型）。

- 打开 `<IS_HOME>/repository/conf/identity/identity.xml` 文件，取消 `<OAuth>` 元素下以下条目的注释：

```
<IdentityOAuthTokenGenerator>org.wso2.carbon.identity.oauth2.token.JWTTokenIssuer</IdentityOAuthTokenGenerator>
```

- 重启服务器。
- 配置一个 [OAuth 服务提供商](https://docs.wso2.com/display/IS540/Adding+and+Configuring+a+Service+Provider)。
- 使用已知的[授权类型（grant type）](https://docs.wso2.com/display/IS540/OAuth+2.0+Grant+Types)向 WSO2 Identity Server 发起访问令牌请求。例如，以下 cURL 命令展示了通过[客户端凭据授权（Client Credentials Grant）](https://docs.wso2.com/display/IS540/Client+Credentials+Grant)发起访问令牌请求的语法：
  - 进入服务提供商（Service Provider）页面，展开 `Inbound Authentication Configurations`，再展开 `OAuth/OpenID Connect Configuration`。
    - 复制 OAuth Client Key 作为 `<CLIENT_ID>` 的值。
    - 复制 OAuth Client Secret 作为 `<CLIENT_SECRET>` 的值。
  - 默认情况下，`<IS_HOST>` 为 `localhost`。但如果使用公网 IP，则需指定对应的 IP 地址或域名。
  - 默认情况下，`<IS_HTTPS_PORT>` 设置为 `9443`。如果端口偏移量（port offset）增加了 `n`，则默认端口值也需要相应增加 `n`。

请求格式：

```
curl -u <CLIENT_ID>:<CLIENT_SECRET> -k -d "grant_type=client_credentials" -H "Content-Type:application/x-www-form-urlencoded" https://<IS_HOST>:<IS_HTTPS_PORT>/oauth2/token
```

示例：

```
curl -u PoEgXP6uVO45IsENRngDXj5Au5Ya:eKsw6z8CtOJVBtrOWvhRWL4TUCga -k -d "grant_type=client_credentials" -H "Content-Type:application/x-www-form-urlencoded" https://localhost:9443/oauth2/token
```

响应将返回如下所示的自包含 JWT 访问令牌：

```
{
  "access_token": "eyJ4NXQiOiJOVEF4Wm1NeE5ETXlaRGczTVRVMVpHTTBNekV6T0RKaFpXSTRORE5sWkRVMU9HRmtOakZpTVEiLCJraWQiOiJOVEF4Wm1NeE5ETXlaRGczTVRVMVpHTTBNekV6T0RKaFpXSTRORE5sWkRVMU9HRmtOakZpTVEiLCJhbGciOiJSUzI1NiJ9.eyJhdWQiOiJQb0VnWFA2dVZPNDVJc0VOUm5nRFhqNUF1NVlhIiwiYXpwIjoiUG9FZ1hQNnVWTzQ1SXNFTlJuZ0RYajVBdTVZYSIsImlzcyI6Imh0dHBzOlwvXC9sb2NhbGhvc3Q6OTQ0M1wvb2F1dGgyXC90b2tlbiIsImV4cCI6MTUzNDg5MTc3OCwiaWF0IjoxNTM0ODg4MTc4LCJqdGkiOiIxODQ0MzI5Yy1kNjVhLTQ4YTMtODIyOC05ZGY3M2ZlODNkNTYifQ.ELZ8ujk2Xp9xTGgMqnCa5ehuimaAPXWlSCW5QeBbTJIT4M5OB_2XEVIV6p89kftjUdKu50oiYe4SbfrxmLm6NGSGd2qxkjzJK3SRKqsrmVWEn19juj8fz1neKtUdXVHuSZu6ws_bMDy4f_9hN2Jv9dFnkoyeNT54r4jSTJ4A2FzN2rkiURheVVsc8qlm8O7g64Az-5h4UGryyXU4zsnjDCBKYk9jdbEpcUskrFMYhuUlj1RWSASiGhHHHDU5dTRqHkVLIItfG48k_fb-ehU60T7EFWH1JBdNjOxM9oN_yb0hGwOjLUyCUJO_Y7xcd5F4dZzrBg8LffFmvJ09wzHNtQ",
  "token_type": "Bearer",
  "expires_in": 3600
}
```

### 4. JWT 声明（claim）

收到的访问令牌是一个经过签名的 JSON Web Token（JWT）。使用 JWT 解码器解码该访问令牌，可以查看包含以下 JWT 声明（claim）的载荷（payload）：

| 声明名称 | 类型 | 声明值 |
| :--: | :--: | :--: |
| iss | _string_ | JWT 的颁发者。此处返回 Resident Identity Provider 的 OAuth2/OpenID Connect Inbound Authentication 配置中的 `> Identity Provider Entity Id` 值。 |
| aud | _string array_ | 令牌受众列表。此处包含该 JWT 所面向的 OAuth 客户端的客户端标识符。 |
| azp | _string_ | 令牌颁发给的授权方。此处包含颁发该令牌的 OAuth 客户端的客户端标识符。 |
| iat | _integer_ | 令牌颁发时间。 |
| exp | _integer_ | 令牌过期时间。 |
| jti | _string_ | JWT 令牌的唯一标识符。 |
| policy | _string_ | 应用于 STS 临时凭据的预定义策略名称。（推荐） |

使用上述 `access_token`，我们可以向 OpenStor 发起 STS 请求以获取用于 OpenStor API 操作的临时凭据。OpenStor STS API 使用 [JSON Web Key Set 端点](https://docs.wso2.com/display/IS541/JSON+Web+Key+Set+Endpoint)校验 JWT 是否有效且签名正确。

**建议为 JWT 服务提供商将 `policy` 设置为自定义声明（claim），具体配置方法请参考[为服务提供商配置声明](https://docs.wso2.com/display/IS550/Configuring+Claims+for+a+Service+Provider)和[使用 JWT Bearer 授权类型处理自定义声明](https://docs.wso2.com/display/IS550/Handling+Custom+Claims+with+the+JWT+Bearer+Grant+Type)。**

### 5. 为 OpenStor 配置 OpenID 配置 URL

OpenStor 服务端使用环境变量 `OPENSTOR_IDENTITY_OPENID_CONFIG_URL` 接收 OpenID 配置 URL，该环境变量接受单个条目。

```
export OPENSTOR_IDENTITY_OPENID_CONFIG_URL=https://localhost:9443/oauth2/oidcdiscovery/.well-known/openid-configuration
export OPENSTOR_IDENTITY_OPENID_CLIENT_ID="843351d4-1080-11ea-aa20-271ecba3924a"
openstor server /mnt/data
```

假设已按照 [OpenStor STS 快速入门指南](/topics/zh-cn-sts/)配置好 OpenStor 服务端以支持 STS API，执行以下命令即可从 OpenStor 服务端获取临时凭据：

```
go run client-grants.go -cid PoEgXP6uVO45IsENRngDXj5Au5Ya -csec eKsw6z8CtOJVBtrOWvhRWL4TUCga

##### Credentials
{
	"accessKey": "IRBLVDGN5QGMDCMO1X8V",
	"secretKey": "KzS3UZKE7xqNdtRbKyfcWgxBS6P1G4kwZn4DXKuY",
	"expiration": "2018-08-21T15:49:38-07:00",
	"sessionToken": "eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3NLZXkiOiJJUkJMVkRHTjVRR01EQ01PMVg4ViIsImF1ZCI6IlBvRWdYUDZ1Vk80NUlzRU5SbmdEWGo1QXU1WWEiLCJhenAiOiJQb0VnWFA2dVZPNDVJc0VOUm5nRFhqNUF1NVlhIiwiZXhwIjoxNTM0ODkxNzc4LCJpYXQiOjE1MzQ4ODgxNzgsImlzcyI6Imh0dHBzOi8vbG9jYWxob3N0Ojk0NDMvb2F1dGgyL3Rva2VuIiwianRpIjoiMTg0NDMyOWMtZDY1YS00OGEzLTgyMjgtOWRmNzNmZTgzZDU2In0.4rKsZ8VkZnIS_ALzfTJ9UbEKPFlQVvIyuHw6AWTJcDFDVgQA2ooQHmH9wUDnhXBi1M7o8yWJ47DXP-TLPhwCgQ"
}
```

现在可以使用这些凭据执行 OpenStor API 操作，它们将在 1 小时后自动过期。要进一步了解凭据有效期及客户端授权（Client Grants）STS API，请参阅[此处](/topics/zh-cn-sts-client-grants/)。

## 进一步探索

- [OpenStor STS 快速入门指南](/topics/zh-cn-sts/)
- [OpenStor 文档](/topics/zh-cn/)

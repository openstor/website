+++
title = "Keycloak 快速入门指南"
description = "Keycloak 是一款面向现代应用与服务的开源身份与访问管理解决方案，本文档介绍如何为 OpenStor 配置 Keycloak 身份提供商支持。"
+++

Keycloak 是一款面向现代应用与服务的开源身份与访问管理（IAM）解决方案。本文档介绍如何为 OpenStor 配置 Keycloak 身份提供商支持。

## 前提条件

按照 [Keycloak 安装指南](https://www.keycloak.org/docs/latest/getting_started/index.html)安装并配置 Keycloak 服务器（完成至 3.4 节）。

### 配置 Keycloak 界面

- 进入 `Clients`
  - 点击 `account`
  - 进入 `Settings`
  - 启用 `Implicit Flow`
  - 点击 `Save` 保存

- 进入 `Users`
  - 点击目标用户
  - 进入 `Attribute`，新增一条属性：`Key` 为 `policy`，`Value` 为 OpenStor 上对应的 `policy` 名称（例如 `readwrite`）
  - 添加并保存

- 进入 `Clients`
  - 点击 `account`
  - 进入 `Settings`，将 `Valid Redirect URIs` 设为 `*`，展开 `Advanced Settings` 并将 `Access Token Lifespan` 设为 `1 Hours`
  - 点击 `Save` 保存

- 进入 `Clients`
  - 点击 `account`
  - 进入 `Mappers`
  - 点击 `Create`
    - `Name` 填写任意文本
    - `Mapper Type` 选择 `User Attribute`
    - `User Attribute` 填写 `policy`
    - `Token Claim Name` 填写 `policy`
    - `Claim JSON Type` 选择 `string`
  - 点击 `Save` 保存

- 访问 `http://localhost:8080/auth/realms/openstor/.well-known/openid-configuration` 验证 OpenID 发现文档，确认其中包含 `authorization_endpoint` 和 `jwks_uri`。

### 配置 OpenStor

```
$ export OPENSTOR_ROOT_USER=openstor
$ export OPENSTOR_ROOT_PASSWORD=openstor123
$ openstor server /mnt/export
```

以下是配置 OpenID Connect 的所有可用选项：

```
openstor-cli admin config set myopenstor/ identity_openid

KEY:
identity_openid  enable OpenID SSO support

ARGS:
config_url*   (url)       openid discovery document e.g. "https://accounts.google.com/.well-known/openid-configuration"
client_id     (string)    unique public identifier for apps e.g. "292085223830.apps.googleusercontent.com"
claim_name    (string)    JWT canned policy claim name, defaults to "policy"
claim_prefix  (string)    JWT claim namespace prefix e.g. "customer1/"
scopes        (csv)       Comma separated list of OpenID scopes for server, defaults to advertised scopes from discovery document e.g. "email,admin"
comment       (sentence)  optionally add a comment to this setting
```

以及基于环境变量（ENV）的配置选项：

```
openstor-cli admin config set myopenstor/ identity_openid --env

KEY:
identity_openid  enable OpenID SSO support

ARGS:
OPENSTOR_IDENTITY_OPENID_CONFIG_URL*   (url)       openid discovery document e.g. "https://accounts.google.com/.well-known/openid-configuration"
OPENSTOR_IDENTITY_OPENID_CLIENT_ID     (string)    unique public identifier for apps e.g. "292085223830.apps.googleusercontent.com"
OPENSTOR_IDENTITY_OPENID_CLAIM_NAME    (string)    JWT canned policy claim name, defaults to "policy"
OPENSTOR_IDENTITY_OPENID_CLAIM_PREFIX  (string)    JWT claim namespace prefix e.g. "customer1/"
OPENSTOR_IDENTITY_OPENID_SCOPES        (csv)       Comma separated list of OpenID scopes for server, defaults to advertised scopes from discovery document e.g. "email,admin"
OPENSTOR_IDENTITY_OPENID_COMMENT       (sentence)  optionally add a comment to this setting
```

使用 `config_url` 和 `client_id` 设置 `identity_openid` 配置，然后重启 OpenStor：

```
~ openstor-cli admin config set myopenstor identity_openid config_url="http://localhost:8080/auth/realms/openstor/.well-known/openid-configuration" client_id="account"
```

> 注意：你可以配置 `scopes` 参数以限制 OpenStor 向 IdP 请求的 OpenID 作用域（scopes），例如设置为 `"openid,policy_role_attribute"`，其中 `policy_role_attribute` 是一个将名为 `policy` 的角色属性映射到 Keycloak 返回的 `policy` 声明（claim）的 `client_scope` / `client_mapper`。

配置成功后重启 OpenStor 实例：

```
openstor-cli admin service restart myopenstor
```

### 使用 WebIdentity API

你可以点击[此处](http://localhost:8080/auth/admin/master/console/#/realms/openstor/clients)列出的任意客户端来查找 Client ID。如果按照上述步骤配置，默认的 Client ID 为 `account`。

```
$ go run docs/sts/web-identity.go -cid account -csec 072e7f00-4289-469c-9ab2-bbe843c7f5a8  -config-ep "http://localhost:8080/auth/realms/openstor/.well-known/openid-configuration" -port 8888
2018/12/26 17:49:36 listening on http://localhost:8888/
```

这将打开 Keycloak 登录页面；登录成功后，屏幕上将输出 STS（安全令牌服务）临时凭据以及使用该凭据发现的存储桶列表，例如：

```
{
  "buckets": [
    "bucket-x"
  ],
  "credentials": {
    "AccessKeyID": "6N2BALX7ELO827DXS3GK",
    "SecretAccessKey": "23JKqAD+um8ObHqzfIh+bfqwG9V8qs9tFY6MqeFR+xxx",
    "SessionToken": "eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3NLZXkiOiI2TjJCQUxYN0VMTzgyN0RYUzNHSyIsImFjciI6IjAiLCJhdWQiOiJhY2NvdW50IiwiYXV0aF90aW1lIjoxNTY5OTEwNTUyLCJhenAiOiJhY2NvdW50IiwiZW1haWxfdmVyaWZpZWQiOmZhbHNlLCJleHAiOjE1Njk5MTQ1NTQsImlhdCI6MTU2OTkxMDk1NCwiaXNzIjoiaHR0cDovL2xvY2FsaG9zdDo4MDgxL2F1dGgvcmVhbG1zL2RlbW8iLCJqdGkiOiJkOTk4YTBlZS01NDk2LTQ4OWYtYWJlMi00ZWE5MjJiZDlhYWYiLCJuYmYiOjAsInBvbGljeSI6InJlYWR3cml0ZSIsInByZWZlcnJlZF91c2VybmFtZSI6Im5ld3VzZXIxIiwic2Vzc2lvbl9zdGF0ZSI6IjJiYTAyYTI2LWE5MTUtNDUxNC04M2M1LWE0YjgwYjc4ZTgxNyIsInN1YiI6IjY4ZmMzODVhLTA5MjItNGQyMS04N2U5LTZkZTdhYjA3Njc2NSIsInR5cCI6IklEIn0._UG_-ZHgwdRnsp0gFdwChb7VlbPs-Gr_RNUz9EV7TggCD59qjCFAKjNrVHfOSVkKvYEMe0PvwfRKjnJl3A_mBA"",
    "SignerType": 1
  }
}
```

> 注意：你可以使用 `-cscopes` 参数限制所请求的作用域（scopes），例如设置为 `"openid,policy_role_attribute"`，其中 `policy_role_attribute` 是一个将名为 `policy` 的角色属性映射到 Keycloak 返回的 `policy` 声明（claim）的 `client_scope` / `client_mapper`。

现在即可使用这些凭据执行 OpenStor API 操作。

### 使用 OpenStor Dashboard OIDC 进行浏览器访问

服务端不提供内置 OpenID 登录页面或内置 Web UI。请使用位于 [openstor/dashboard](https://github.com/openstor/dashboard) 仓库中的独立 [OpenStor Dashboard](/topics/zh-cn-dashboard/)（`dashboard` 二进制、`ghcr.io/openstor/dashboard` 镜像），并启用 `--auth-mode oidc`。管理员需配置 Dashboard 的固定 HTTPS 颁发者（issuer）/客户端 ID、`--public-url` 浏览器 HTTPS 源与 `<public-url>/api/oidc/callback` 回调地址、浏览器 TLS 证书/私钥，以及具有独立 CA 信任的实际 S3/Admin HTTPS URL。请将 Dashboard 的回调地址注册到 Keycloak 中。每位浏览器用户均使用各自的服务端颁发 STS 凭据与权限；共享管理员别名不属于独立用户登录。Dashboard 不读取 CLI 别名或 CLI 配置，且 OIDC IAM 管理保持只读。上述 STS API 示例仍然可用。

## 进一步探索

- [OpenStor STS 快速入门指南](/topics/zh-cn-sts/)
- [OpenStor 文档](/topics/zh-cn/)

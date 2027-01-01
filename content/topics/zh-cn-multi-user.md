+++
title = "OpenStor 多用户快速入门指南"
description = "除启动时提供的根凭据外，OpenStor 还支持长期有效的 IAM 用户。新用户在直接附加策略或通过已启用的用户组获得策略之前，没有任何 S3 权限。"
+++

除启动时提供的根凭据外，OpenStor 还支持长期有效的 IAM 用户。新用户在直接附加策略或通过已启用的用户组获得策略之前，没有任何 S3 权限。本指南使用 [OpenStor CLI](https://github.com/openstor/openstor-cli) 创建用户、用户组和策略。

## 先决条件

- 安装 [OpenStor](https://github.com/openstor/openstor/blob/main/README.md) 及当前版本的 [OpenStor CLI](https://github.com/openstor/openstor-cli)。
- 使用根凭据，或已获授权执行相应管理操作的 IAM 账号。
- 可用的原生 IAM 与 service account 管理操作取决于所使用账户的权限。

Admin API 操作要求在启动 OpenStor 时启用原生管理监听器，因为 9000 端口的 S3 监听器绝不提供 `/openstor/admin/v3/*`。纯 HTTP 本地使用请将两个监听器绑定到显式回环地址。导出 `OPENSTOR_ROOT_USER` 与 `OPENSTOR_ROOT_PASSWORD` 后运行：

```sh
openstor server --address "127.0.0.1:9000" --console-address "127.0.0.1:9001" /data
```

然后用 `--admin-url` 配置管理员别名：

```sh
openstor-cli alias set myopenstor http://localhost:9000 "$OPENSTOR_ROOT_USER" "$OPENSTOR_ROOT_PASSWORD" --admin-url http://localhost:9001 --api S3v4 --path on
```

位置参数 URL（`http://localhost:9000`）为 S3/STS 端点，`--admin-url http://localhost:9001` 指向 `--console-address` 管理监听器（请替换为实际部署地址）。管理 URL 为根 URL，不包含 `/openstor/` 或 `/openstor/admin/v3`。需要时请分别配置 S3 与 Admin 的 CA 信任：S3 使用 `--ca`/`caFile`（`OPENSTOR_CLI_CA`/`OPENSTOR_CLI_CA_<alias>`），Admin 使用 `--admin-ca`/`adminCAFile`（`OPENSTOR_CLI_ADMIN_CA`/`OPENSTOR_CLI_ADMIN_CA_<alias>`），其优先级与故障关闭行为见 [CLI 端点 TLS 指南](/topics/zh-cn-cli-sdk/#cli-endpoint-ca)；两个端点绝不隐式继承彼此的信任。管理监听器使用 `--console-address` 与可选的 `--console-certs-dir`，提供 Admin API 与位于 `/openstor/console/` 的内嵌 [OpenStor Console](/topics/zh-cn-dashboard/)。OpenStor CLI 使用 OpenStor 的 `/openstor/admin/v3` 管理协议。

## 创建带策略的用户 {#create-a-user-with-a-policy}

内置的 S3 策略包括 `writeonly`、`readonly` 和 `readwrite`，它们作用于所有存储桶。`diagnostics` 授予部分管理诊断权限，`consoleAdmin` 授予所有管理操作和 S3 操作权限。如需将访问权限限制到单个存储桶或前缀，请使用自定义策略。

创建 `getonly.json`。该策略仅允许从 `my-bucketname` 下载对象，不允许列举存储桶或上传对象。

```sh
cat > getonly.json <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Action": ["s3:GetObject"],
      "Effect": "Allow",
      "Resource": ["arn:aws:s3:::my-bucketname/*"]
    }
  ]
}
EOF
```

上传策略、创建用户并附加策略：

```sh
openstor-cli admin policy add myopenstor getonly getonly.json
export OPENSTOR_TEST_USER_PASSWORD="$(openssl rand -hex 32)"
# Save this password in your secret store before creating the account.
openstor-cli admin user add myopenstor newuser "$OPENSTOR_TEST_USER_PASSWORD"
openstor-cli admin policy set myopenstor getonly user=newuser
```

在另一个 Shell 中使用时，请从已保存的密钥中恢复 `OPENSTOR_TEST_USER_PASSWORD`。要测试下载功能，请先使用管理员别名创建存储桶和对象：

```sh
openstor-cli mb myopenstor/my-bucketname
printf 'hello OpenStor\n' > my-objectname
openstor-cli cp my-objectname myopenstor/my-bucketname/my-objectname
openstor-cli alias set myopenstor-newuser http://localhost:9000 newuser "$OPENSTOR_TEST_USER_PASSWORD" --api S3v4 --path on
openstor-cli cat myopenstor-newuser/my-bucketname/my-objectname
```

## 创建用户组

```sh
openstor-cli admin group add myopenstor newgroup newuser
openstor-cli admin policy set myopenstor getonly group=newgroup
```

直接附加到用户的策略以及所属已启用用户组的策略会一并评估。禁用用户组会禁用通过该用户组授予的访问权限，但不会禁用组内用户或其直接附加的策略。

## 查看与修改访问权限

```sh
openstor-cli admin user list myopenstor
openstor-cli admin user info myopenstor newuser
openstor-cli admin group list myopenstor
openstor-cli admin group info myopenstor newgroup
```

将直接附加的策略替换为内置的上传策略：

```sh
openstor-cli admin policy set myopenstor writeonly user=newuser
openstor-cli admin policy set myopenstor writeonly group=newgroup
```

`writeonly` 是内置策略。名为 `putonly` 的策略必须先显式创建后才能附加。

## 禁用、启用和删除账号

禁用并重新启用用户或用户组：

```sh
openstor-cli admin user disable myopenstor newuser
openstor-cli admin user enable myopenstor newuser
openstor-cli admin group disable myopenstor newgroup
openstor-cli admin group enable myopenstor newgroup
```

在删除空用户组和用户之前，先将用户从用户组中移除：

```sh
openstor-cli admin group remove myopenstor newgroup newuser
openstor-cli admin group remove myopenstor newgroup
openstor-cli admin user remove myopenstor newuser
```

### 策略变量
您可以在 *Resource* 元素以及 *Condition* 元素的字符串比较中使用策略变量。

在 Resource 元素中使用策略变量时，仅可用于 ARN 的资源部分（即第 5 个冒号 `:` 之后的部分）。您不能使用变量替换 ARN 中第 5 个冒号之前的任何部分，例如服务或账号。以下策略可附加到用户组，它为组内的每个用户授予对 OpenStor 中各自专属对象（即各自的“主目录”）的读写权限。

```
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Action": ["s3:ListBucket"],
      "Effect": "Allow",
      "Resource": ["arn:aws:s3:::mybucket"],
      "Condition": {"StringLike": {"s3:prefix": ["${aws:username}/*"]}}
    },
    {
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Effect": "Allow",
      "Resource": ["arn:aws:s3:::mybucket/${aws:username}/*"]
    }
  ]
}
```

如果用户使用通过 OpenID Connect 授权的 STS（安全令牌服务）凭据进行身份验证，OpenStor 允许使用 JWT 规范中定义的所有 `jwt:*` 变量；不支持自定义的 `jwt:*` 或扩展声明。

基于 OpenID 的 STS 支持的策略变量列表如下：
```
"jwt:sub"
"jwt:iss"
"jwt:aud"
"jwt:jti"
"jwt:upn"
"jwt:name"
"jwt:groups"
"jwt:given_name"
"jwt:family_name"
"jwt:middle_name"
"jwt:nickname"
"jwt:preferred_username"
"jwt:profile"
"jwt:picture"
"jwt:website"
"jwt:email"
"jwt:gender"
"jwt:birthdate"
"jwt:phone_number"
"jwt:address"
"jwt:scope"
"jwt:client_id"
```

以下示例展示了如何为 OpenID 用户授予 OpenStor 中专属目录（各自的“主目录”）的读写权限。
```
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Action": ["s3:ListBucket"],
      "Effect": "Allow",
      "Resource": ["arn:aws:s3:::mybucket"],
      "Condition": {"StringLike": {"s3:prefix": ["${jwt:preferred_username}/*"]}}
    },
    {
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Effect": "Allow",
      "Resource": ["arn:aws:s3:::mybucket/${jwt:preferred_username}/*"]
    }
  ]
}
```

如果用户使用通过 AD/LDAP 授权的 STS 凭据进行身份验证，OpenStor 允许使用 `ldap:*` 变量，当前仅支持 `ldap:user`。以下示例展示了如何为 LDAP 用户授予专属目录（各自的“主目录”）的读写权限。
```
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Action": ["s3:ListBucket"],
      "Effect": "Allow",
      "Resource": ["arn:aws:s3:::mybucket"],
      "Condition": {"StringLike": {"s3:prefix": ["${ldap:user}/*"]}}
    },
    {
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Effect": "Allow",
      "Resource": ["arn:aws:s3:::mybucket/${ldap:user}/*"]
    }
  ]
}
```

#### 所有请求中可用的通用信息

- *aws:CurrentTime* - 可用于检查日期和时间的条件。
- *aws:EpochTime* - 以纪元时间（Unix 时间戳）表示的日期，用于日期/时间条件。
- *aws:PrincipalType* - 表示主体是账号（根凭据）、用户（OpenStor 用户）还是扮演的角色（STS）。
- *aws:SecureTransport* - 布尔值，表示请求是否通过 TLS 发送。
- *aws:SourceIp* - 请求方的 IP 地址，用于 IP 地址条件。如果在 Nginx 等代理后运行，OpenStor 会保留源 IP。

```
{
  "Version": "2012-10-17",
  "Statement": {
    "Effect": "Allow",
    "Action": "s3:ListBucket*",
    "Resource": "arn:aws:s3:::mybucket",
    "Condition": {"IpAddress": {"aws:SourceIp": "203.0.113.0/24"}}
  }
}
```

- *aws:UserAgent* - 包含请求方客户端应用信息的字符串。该字符串由客户端生成，可能不可靠。您只能对标准化了 User-Agent 字符串的 `openstor-cli` 或 OpenStor SDK 使用此上下文键。
- *aws:username* - 包含当前用户友好名称的字符串；在 `AssumeRole` 请求中，该值会指向 STS 临时凭据，因此在 OpenID Connect 场景下请改用 `jwt:preferred_username`，在 AD/LDAP 场景下请改用 `ldap:user`。在 OpenStor 中，*aws:userid* 是 *aws:username* 的别名。


## 延伸阅读
- [OpenStor CLI 使用指南](https://github.com/openstor/openstor-cli/blob/main/docs/usage.md)
- [OpenStor STS 快速入门指南](/topics/zh-cn-sts/)
- [OpenStor 管理多用户指南](/topics/zh-cn-admin/)

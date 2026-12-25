+++
title = "Dex 快速入门指南"
description = "Dex 是一个使用 OpenID Connect 为应用提供身份认证的身份服务。Dex 通过连接器充当其他身份提供商的门户，可以将认证委派给 LDAP、SAML 或其他身份提供商。"
+++

Dex 是一个使用 OpenID Connect 为应用提供身份认证的身份服务。Dex 通过“连接器（connector）”充当其他身份提供商的门户，从而将身份认证委派给 LDAP 服务器、SAML 提供商，或 GitHub、Google 和 Active Directory 等主流身份提供商。客户端只需编写一次与 Dex 通信的认证逻辑，随后由 Dex 负责处理对应后端的协议。

## 前提条件

按照 [Dex 入门指南](https://dexidp.io/docs/getting-started/)安装 Dex。

### 启动 Dex

```
~ ./bin/dex serve dex.yaml
time="2020-07-12T20:45:50Z" level=info msg="config issuer: http://127.0.0.1:5556/dex"
time="2020-07-12T20:45:50Z" level=info msg="config storage: sqlite3"
time="2020-07-12T20:45:50Z" level=info msg="config static client: Example App"
time="2020-07-12T20:45:50Z" level=info msg="config connector: mock"
time="2020-07-12T20:45:50Z" level=info msg="config connector: local passwords enabled"
time="2020-07-12T20:45:50Z" level=info msg="config response types accepted: [code token id_token]"
time="2020-07-12T20:45:50Z" level=info msg="config using password grant connector: local"
time="2020-07-12T20:45:50Z" level=info msg="config signing keys expire after: 3h0m0s"
time="2020-07-12T20:45:50Z" level=info msg="config id tokens valid for: 3h0m0s"
time="2020-07-12T20:45:50Z" level=info msg="listening (http) on 0.0.0.0:5556"
```

### 使用 Dex 配置 OpenStor 服务端

```
~ export OPENSTOR_IDENTITY_OPENID_CLAIM_NAME=name
~ export OPENSTOR_IDENTITY_OPENID_CONFIG_URL=http://127.0.0.1:5556/dex/.well-known/openid-configuration
~ openstor server ~/test
```

### 运行 `web-identity.go`

```
~ go run web-identity.go -cid example-app -csec ZXhhbXBsZS1hcHAtc2VjcmV0 \
     -config-ep http://127.0.0.1:5556/dex/.well-known/openid-configuration \
     -cscopes groups,openid,email,profile
```

```
~ openstor-cli admin policy add admin allaccess.json
```

`allaccess.json` 的内容如下：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:*"
      ],
      "Resource": [
        "arn:aws:s3:::*"
      ]
    }
  ]
}
```

### 访问 http://localhost:8080

浏览器将被重定向至 Dex 登录页面——点击“Login with email”，输入以下用户名和密码：

> username: admin@example.com
> password: password

然后点击“Grant access”。

此时浏览器中将显示存储桶列表输出，以及从 OpenStor 获取到的临时凭据：

```
{
	"buckets": [
		"dl.openstor.equipment",
		"dl.openstor.service-fulfillment",
		"testbucket"
	],
	"credentials": {
		"AccessKeyID": "Q31CVS1PSCJ4OTK2YVEM",
		"SecretAccessKey": "rmDEOKARqKYmEyjWGhmhLpzcncyu7Jf8aZ9bjDic",
		"SessionToken": "eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3NLZXkiOiJRMzFDVlMxUFNDSjRPVEsyWVZFTSIsImF0X2hhc2giOiI4amItZFE2OXRtZEVueUZaMUttNWhnIiwiYXVkIjoiZXhhbXBsZS1hcHAiLCJlbWFpbCI6ImFkbWluQGV4YW1wbGUuY29tIiwiZW1haWxfdmVyaWZpZWQiOnRydWUsImV4cCI6IjE1OTQ2MDAxODIiLCJpYXQiOjE1OTQ1ODkzODQsImlzcyI6Imh0dHA6Ly8xMjcuMC4wLjE6NTU1Ni9kZXgiLCJuYW1lIjoiYWRtaW4iLCJzdWIiOiJDaVF3T0dFNE5qZzBZaTFrWWpnNExUUmlOek10T1RCaE9TMHpZMlF4TmpZeFpqVTBOallTQld4dlkyRnMifQ.nrbzIJz99Om7TvJ04jnSTmhvlM7aR9hMM1Aqjp2ONJ1UKYCvegBLrTu6cYR968_OpmnAGJ8vkd7sIjUjtR4zbw",
		"SignerType": 1
	}
}
```

至此，你已成功为 OpenStor 配置了 Dex 身份提供商（IdP）。

> 注意：Dex 支持通过外部连接器使用组（groups），因此你可以将 `groups` 用作策略声明（claim），而不必使用 `name`。

```
export OPENSTOR_IDENTITY_OPENID_CLAIM_NAME=groups
```

并使用 `openstor-cli admin policy add myopenstor/ <group_name> group-access.json` 在 OpenStor 上添加相应的策略。

## 进一步探索

- [OpenStor STS 快速入门指南](/topics/zh-cn-sts/)
- [OpenStor 文档](/topics/zh-cn/)

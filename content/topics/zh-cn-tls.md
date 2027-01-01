+++
title = "使用 TLS 安全访问 OpenStor 服务"
description = "本文介绍如何在 Linux 和 Windows 上为 OpenStor 服务配置 TLS。"
+++

本文介绍如何在 Linux 和 Windows 上为 OpenStor 服务配置 TLS。

## 1. 前提条件

* 按照[本仓库的安装说明](https://github.com/openstor/openstor/blob/main/README_zh_CN.md#安装方式)安装 OpenStor Server。

## 2. 配置已存在的证书

如果你已经有私钥和公钥证书，你需要将它们拷贝到OpenStor的config/`certs`文件夹,分别取名为`private.key` 和 `public.crt`。

可使用 `--certs-dir` 指定自定义证书目录。当服务端通过 `--console-address` 启用原生管理监听器（Admin API、内嵌 Console、OIDC 路由与运行时引导）时，可用 `--console-certs-dir` 为该监听器提供独立证书目录；该参数要求同时设置 `--console-address`，目录中必须包含 `public.crt` 与 `private.key`（如果与 `--certs-dir` 指向同一目录，管理监听器会复用 S3 TLS 密钥对）。

如果这个证书是被证书机构签发的，`public.crt`应该是服务器的证书，任何中间体的证书以及CA的根证书的级联。

## 3. 生成证书

### Linux

OpenStor在Linux只支持使用PEM格式的key/certificate。

#### 使用 Let's Encrypt

更多信息，请访问 [这里](https://certbot.eff.org/)

#### 使用 generate_cert.go (self-signed certificate)

你需要下载 [generate_cert.go](https://golang.org/src/crypto/tls/generate_cert.go?m=text)，它是一个简单的go工具，可以生成自签名的证书，不过大多数情况下用着都是木有问题的。

`generate_cert.go` 已经提供了带有DNS和IP条目的SAN证书:

```sh
go run generate_cert.go -ca --host "10.10.0.3"
```

#### 使用 OpenSSL:

生成私钥:

```sh
openssl genrsa -out private.key 2048
```

生成自签名证书:

```sh
openssl req -new -x509 -days 3650 -key private.key -out public.crt -subj "/C=US/ST=state/L=location/O=organization/CN=domain"
```

### Windows

OpenStor在Windows上只支持PEM格式的key/certificate，目前不支持PFX证书。

#### 安装 GnuTLS

下载并解压[GnuTLS](http://www.gnutls.org/download.html)

确保将解压后的binary路径加入到系统路径中。

```
setx path "%path%;C:\Users\MyUser\Downloads\gnutls-3.4.9-w64\bin"
```

你可能需要重启powershell控制台来使其生效。

#### 生成private.key

运行下面的命令来生成 `private.key`

```
certtool.exe --generate-privkey --outfile private.key
```

#### 生成public.crt

创建文件`cert.cnf`，填写必要信息来生成证书。

```
# X.509 Certificate options
#
# DN options

# The organization of the subject.
organization = "Example Inc."

# The organizational unit of the subject.
#unit = "sleeping dept."

# The state of the certificate owner.
state = "Example"

# The country of the subject. Two letter code.
country = "EX"

# The common name of the certificate owner.
cn = "Sally Certowner"

# In how many days, counting from today, this certificate will expire.
expiration_days = 365

# X.509 v3 extensions

# DNS name(s) of the server
dns_name = "localhost"

# (Optional) Server IP address
ip_address = "127.0.0.1"

# Whether this certificate will be used for a TLS server
tls_www_server

# Whether this certificate will be used to encrypt data (needed
# in TLS RSA ciphersuites). Note that it is preferred to use different
# keys for encryption and signing.
encryption_key
```

生成公钥证书

```
certtool.exe --generate-self-signed --load-privkey private.key --template cert.cnf --outfile public.crt
```

## 4. 安装第三方CAs

OpenStor可以配置成连接其它服务，不管是OpenStor节点还是像NATs、Redis这些。如果这些服务用的不是在已知证书机构注册的证书，你可以让OpenStor服务信任这些CA，怎么做呢，将这些证书放到OpenStor配置路径下
* **Linux:** `~/.openstor/certs/CAs/`
* **Windows**: `C:\Users\<Username>\.openstor\certs\CAs`

### OpenStor CLI 端点 CA 指南

`openstor-cli` 支持对称的端点级 CA 覆盖，而不必仅依赖全局信任：

- S3/STS：`--ca`（别名 JSON 键 `caFile`，环境变量 `OPENSTOR_CLI_CA` 或 `OPENSTOR_CLI_CA_<alias>`）。
- Admin/管理端点：`--admin-ca`（别名 JSON 键 `adminCAFile`，环境变量 `OPENSTOR_CLI_ADMIN_CA` 或 `OPENSTOR_CLI_ADMIN_CA_<alias>`）。
- 每个端点独立遵循优先级：命令行参数 → 别名环境变量 → 全局环境变量 → 别名配置 → CLI 全局 Root CAs。
- 显式 CA 材料只替换对应端点的 CLI 全局 `CAs/` 证书池，同时保留操作系统根证书；S3 与 Admin 绝不隐式继承彼此的 CA 信任。
- 选中但为空、不可读或 PEM 无效的 CA 会故障关闭，绝不回退到更低优先级来源或全局 Root CAs。
- CA 材料在客户端缓存查询前解析，其指纹参与缓存键，并应用于兼容的 HTTPS transport；`caFile` 与调用方提供的不兼容 transport 组合会被明确拒绝。
- `openstor-cli alias set` 会在本地校验显式传入的 `--ca`/`--admin-ca` 为可读 PEM，并解析持久化为稳定的绝对路径，使后续从其他工作目录使用该别名仍保持同一 CA。省略 `--api` 时，`alias set` 使用解析后的 S3 CA（包括 `OPENSTOR_CLI_CA_<alias>`/`OPENSTOR_CLI_CA`，且不持久化仅来自环境变量的 CA）进行签名自动探测；显式传入 `--api S3v4` 时跳过探测，`--admin-ca` 仅在本地校验而不探测 Admin 端点。

示例与细节见 [CLI 端点 TLS 与 CA 配置](/topics/zh-cn-cli-sdk/#cli-endpoint-ca)。CLI 始终为纯命令行工具，不添加 Console 功能。

# 了解更多
* [OpenStor快速入门](/topics/zh-cn/)
* [OpenStor客户端权威指南](/topics/zh-cn/)

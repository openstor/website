+++
title = "OpenStor 服务端与内嵌 Console Docker Compose 快速开始"
description = "使用一条 Docker Compose 命令在本地启动带内嵌 OpenStor Console 的单一 OpenStor 服务端，生成自签名开发 CA，并创建专用 Console IAM 用户。"
+++

本本地开发快速开始通过 Docker Compose 运行一个带内嵌 [OpenStor Console](/topics/zh-cn-dashboard/) 的 `ghcr.io/openstor/openstor` 服务端容器。同一个服务端进程在 `https://localhost:9444` 提供 S3/STS，在 `https://localhost:9445` 提供原生管理监听器（Admin API、内嵌 Console、OIDC 路由与运行时引导）。示例会生成本地开发 CA、创建专用 Console IAM 用户，并将所有发布端口仅绑定到 `127.0.0.1`。不存在独立的 Dashboard 服务、二进制或镜像。

> 本示例使用自签名证书和较宽泛的本地开发 IAM 权限，请勿用于生产环境。生产部署应使用受信任的 TLS 证书与受限制的用户级 IAM 策略。

## 下载示例文件

完整示例需要以下文件一起使用。请保存在同一目录，并保留 `scripts/` 子目录：

- [compose.full.yaml](/docs-assets/quickstart/console/compose.full.yaml)
- [.env.example](/docs-assets/quickstart/console/env.example)（站点以 `env.example` 文件名提供，请保存为 `.env.example`）
- [scripts/certs-init.sh](/docs-assets/quickstart/console/scripts/certs-init.sh)
- [scripts/iam-init.sh](/docs-assets/quickstart/console/scripts/iam-init.sh)
- [scripts/console-policy.json](/docs-assets/quickstart/console/scripts/console-policy.json)

```sh
mkdir -p openstor-quickstart/scripts
cd openstor-quickstart
curl -fsSLo compose.full.yaml https://openstor.dev/docs-assets/quickstart/console/compose.full.yaml
curl -fsSLo .env.example https://openstor.dev/docs-assets/quickstart/console/env.example
curl -fsSLo scripts/certs-init.sh https://openstor.dev/docs-assets/quickstart/console/scripts/certs-init.sh
curl -fsSLo scripts/iam-init.sh https://openstor.dev/docs-assets/quickstart/console/scripts/iam-init.sh
curl -fsSLo scripts/console-policy.json https://openstor.dev/docs-assets/quickstart/console/scripts/console-policy.json
chmod +x scripts/*.sh
```

## 1. 复制并编辑环境文件

将两个密码占位符替换为强密钥。初始化脚本会拒绝占位符、过短密钥、默认凭据，以及将 root 用户用作 Console IAM 用户。

```sh
cp .env.example .env
openssl rand -hex 32
# 编辑 .env，设置 OPENSTOR_ROOT_USER、OPENSTOR_ROOT_PASSWORD、
# CONSOLE_IAM_USER 与 CONSOLE_IAM_SECRET。
```

`OPENSTOR_ROOT_USER` 与 `OPENSTOR_ROOT_PASSWORD` 用于配置服务端 root 凭据，也供一次性 `iam-init` 容器通过 HTTPS 创建 IAM 策略与用户使用。浏览器登录只使用 `CONSOLE_IAM_USER` 与 `CONSOLE_IAM_SECRET`，绝不使用 root 凭据。

## 2. 使用一条命令启动服务端与内嵌 Console

```sh
docker compose -f compose.full.yaml up -d
```

Compose 会运行以下服务：

- `certs-init`：一次性 Alpine/OpenSSL 容器，在持久化 `certs` 卷中生成本地开发 CA 与服务端证书。证书主题备用名称包含 `DNS:localhost`、`IP:127.0.0.1` 与 `DNS:openstor`。重复运行时会保留已存在的有效证书。
- `openstor`：运行 `ghcr.io/openstor/openstor:latest server`，通过 `https://localhost:9444` 提供 HTTPS S3/STS，通过 `https://localhost:9445` 提供原生管理监听器，使用 `--address ":9444"`、`--console-address ":9445"`、`--certs-dir /certs/server`、`OPENSTOR_CONSOLE_PUBLIC_URL=https://localhost:9445`、`OPENSTOR_CONSOLE_S3_PUBLIC_URL=https://localhost:9444`、持久化数据卷以及来自 `.env` 的 root 凭据。
- `iam-init`：运行 `ghcr.io/openstor/openstor-cli:latest`，等待 HTTPS 服务端就绪，然后幂等创建/更新 `CONSOLE_IAM_POLICY` 策略（`admin:*` 与 `s3:*`，默认 `console-full-access`），按 `.env` 更新 `CONSOLE_IAM_USER`，并幂等附加该策略。

等待 `iam-init` 与 `certs-init` 完成，且服务端就绪：

```sh
docker compose -f compose.full.yaml ps
```

## 3. 信任本地 CA 并打开内嵌 Console

从 `certs` 卷导出开发 CA：

```sh
docker compose -f compose.full.yaml cp certs-init:/certs/ca.crt ./openstor-local-ca.crt
```

将 `openstor-local-ca.crt` 导入浏览器或操作系统的受信任根证书存储（macOS 钥匙串、Windows 证书存储或 Linux 浏览器/NSS 存储）。请仅在本地开发时信任该证书，完成后移除。

打开 <https://localhost:9445/openstor/console/>，使用 `.env` 中的 `CONSOLE_IAM_USER` 与 `CONSOLE_IAM_SECRET` 登录。S3 客户端使用 <https://localhost:9444>，管理自动化使用 <https://localhost:9445> 上的 Admin API；共享链接接收方同样需要信任该开发 CA。

使用 `docker compose -f compose.full.yaml down` 停止服务。添加 `-v` 会删除命名卷，包括服务端数据与已生成的证书。完整参数、认证、会话有效期、CORS 与移除功能说明见 [OpenStor Console 指南](/topics/zh-cn-dashboard/)。

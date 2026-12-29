+++
title = "OpenStor + Dashboard Docker Compose 快速开始"
description = "使用一条 Docker Compose 命令在本地启动 OpenStor 服务端与 OpenStor Dashboard，生成自签名开发 CA，并创建专用 Dashboard IAM 用户。"
+++

本本地开发快速开始通过 Docker Compose 同时运行 OpenStor 服务端与 [OpenStor Dashboard](/topics/zh-cn-dashboard/)。示例会生成本地开发 CA，提供 HTTPS S3 与 Admin 端点，创建专用 Dashboard IAM 用户，并将所有发布端口仅绑定到 `127.0.0.1`。

> 本示例使用自签名证书和较宽泛的本地开发 IAM 权限，请勿用于生产环境。生产部署应使用受信任的 TLS 证书与受限制的用户级 IAM 策略。示例文件的规范来源位于 [`deploy/`](https://github.com/openstor/dashboard/tree/main/deploy)，下方下载文件为逐字节相同的副本。

## 下载示例文件

完整示例需要以下文件一起使用。请保存在同一目录，并保留 `scripts/` 子目录：

- [compose.full.yaml](/docs-assets/quickstart/dashboard/compose.full.yaml)
- [.env.example](/docs-assets/quickstart/dashboard/env.example)（站点以 `env.example` 文件名提供，请保存为 `.env.example`）
- [scripts/certs-init.sh](/docs-assets/quickstart/dashboard/scripts/certs-init.sh)
- [scripts/iam-init.sh](/docs-assets/quickstart/dashboard/scripts/iam-init.sh)
- [scripts/dashboard-policy.json](/docs-assets/quickstart/dashboard/scripts/dashboard-policy.json)

```sh
mkdir -p openstor-quickstart/scripts
cd openstor-quickstart
curl -fsSLo compose.full.yaml https://openstor.dev/docs-assets/quickstart/dashboard/compose.full.yaml
curl -fsSLo .env.example https://openstor.dev/docs-assets/quickstart/dashboard/env.example
curl -fsSLo scripts/certs-init.sh https://openstor.dev/docs-assets/quickstart/dashboard/scripts/certs-init.sh
curl -fsSLo scripts/iam-init.sh https://openstor.dev/docs-assets/quickstart/dashboard/scripts/iam-init.sh
curl -fsSLo scripts/dashboard-policy.json https://openstor.dev/docs-assets/quickstart/dashboard/scripts/dashboard-policy.json
chmod +x scripts/*.sh
```

## 1. 复制并编辑环境文件

将两个密码占位符替换为强密钥。初始化脚本会拒绝占位符、过短密钥、默认凭据，以及将 root 用户用作 Dashboard 用户。

```sh
cp .env.example .env
openssl rand -hex 32
# 编辑 .env，设置 OPENSTOR_ROOT_USER、OPENSTOR_ROOT_PASSWORD、
# DASHBOARD_IAM_USER 与 DASHBOARD_IAM_SECRET。
```

`OPENSTOR_ROOT_USER` 与 `OPENSTOR_ROOT_PASSWORD` 仅供一次性 `iam-init` 容器通过 HTTPS 创建 IAM 策略与用户使用。浏览器登录只使用 `DASHBOARD_IAM_USER` 与 `DASHBOARD_IAM_SECRET`，绝不使用 root 凭据。

## 2. 使用一条命令启动全栈服务

```sh
docker compose -f compose.full.yaml up -d
```

Compose 会运行以下服务：

- `certs-init`：一次性 Alpine/OpenSSL 容器，在持久化 `certs` 卷中生成本地开发 CA 以及服务端/Dashboard 证书。证书主题备用名称包含 `DNS:localhost`、`IP:127.0.0.1`、`DNS:openstor` 与 `DNS:dashboard`。重复运行时会保留已存在的有效证书。
- `openstor`：运行 `ghcr.io/openstor/openstor:latest server`，通过 `https://localhost:9444` 提供 HTTPS S3，通过 `https://localhost:9445` 提供 HTTPS Admin，使用 `--address ":9444"`、`--admin-address ":9445"`、`--certs-dir /certs/server`、持久化数据卷以及来自 `.env` 的 root 凭据。
- `iam-init`：运行 `ghcr.io/openstor/openstor-cli:latest`，等待 HTTPS 服务端就绪，然后幂等创建/更新 `DASHBOARD_IAM_POLICY` 策略（`admin:*` 与 `s3:*`，默认 `dashboard-full-access`），按 `.env` 更新 `DASHBOARD_IAM_USER`，并幂等附加该策略。
- `dashboard`：运行 `ghcr.io/openstor/dashboard:latest --auth-mode native`，配置 `--s3-url https://openstor:9444`、`--admin-url https://openstor:9445`、`--s3-ca /certs/ca.crt`、`--admin-ca /certs/ca.crt`、`--public-url https://localhost:9443`，浏览器监听 `0.0.0.0:9443` 并仅发布为 `127.0.0.1:9443`，同时配置 `--tls-cert /certs/dashboard/tls.crt`、`--tls-key /certs/dashboard/tls.key` 与 `--data-dir /data`。

`compose.full.yaml` 通过 `--allow-writes`、`--allow-sharing` 与 `--share-url https://localhost:9444` 开启完整功能。若只需只读 Dashboard，请在启动前从 `dashboard` 命令中移除这三个参数；Dashboard 默认只读，且共享功能必须显式提供 `--share-url`。

等待 `iam-init` 与 `certs-init` 完成，且服务端与 Dashboard 就绪：

```sh
docker compose -f compose.full.yaml ps
```

## 3. 信任本地 CA 并打开 Dashboard

从 `certs` 卷导出开发 CA：

```sh
docker compose -f compose.full.yaml cp certs-init:/certs/ca.crt ./openstor-local-ca.crt
```

将 `openstor-local-ca.crt` 导入浏览器或操作系统的受信任根证书存储（macOS 钥匙串、Windows 证书存储或 Linux 浏览器/NSS 存储）。请仅在本地开发时信任该证书，完成后移除。

打开 <https://localhost:9443>，使用 `.env` 中的 `DASHBOARD_IAM_USER` 与 `DASHBOARD_IAM_SECRET` 登录。S3 客户端使用 <https://localhost:9444>，管理 API 使用 <https://localhost:9445>；共享链接接收方同样需要信任该开发 CA。

使用 `docker compose -f compose.full.yaml down` 停止服务。添加 `-v` 会删除命名卷，包括服务端数据、Dashboard 设置与已生成的证书。完整参数与认证配置见 [OpenStor Dashboard 指南](/topics/zh-cn-dashboard/)。

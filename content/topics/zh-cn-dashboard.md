+++
title = "OpenStor Dashboard"
description = "通过直接 TLS 或显式受信任反向代理的 HTTPS 终止运行独立的 OpenStor Dashboard，使用原生 IAM 或 OIDC 登录、显式 Dashboard 参数和独立的用户会话。"
+++

OpenStor Dashboard 是 OpenStor 的独立浏览器管理应用。它位于独立的 [openstor/dashboard](https://github.com/openstor/dashboard) 仓库，提供 `dashboard` 二进制以及 `ghcr.io/openstor/dashboard` 镜像。

Dashboard 与服务端以及 `openstor-cli` 相互独立：

- 服务端不内置 Web UI，也不提供旧版 Web UI。可选的管理（Admin）监听器使用 `--admin-address` 与 `--admin-certs-dir`，仅提供 `/openstor/admin/v3/...` 管理 API。
- CLI 是纯命令行工具。CLI 发行版仅包含 `openstor-cli`，不再附带 console/dashboard 二进制、镜像或本地别名模式。
- Dashboard 不读取 CLI 别名、`$HOME/.openstor-cli/config.json` 或任何其他 CLI 配置文件。它没有 `local` 认证配置档案，也不支持 `--alias` 或 `--config-dir` 兼容模式。
- Dashboard 自有的环境变量统一使用 `OPENSTOR_DASHBOARD_*` 前缀。Dashboard 不读取 `OPENSTOR_CLI_*` 变量。

## Docker Compose 全栈快速开始

本地开发的服务端加 Dashboard 示例见 [Docker Compose 全栈快速开始](/topics/zh-cn-quickstart/)。它会启动 HTTPS OpenStor 服务端，生成本地开发 CA，通过 `ghcr.io/openstor/openstor-cli` 创建专用 Dashboard IAM 用户，并以 `--auth-mode native`、`--s3-url https://openstor:9444`、`--admin-url https://openstor:9445`、指向开发 CA 的 `--s3-ca` 与 `--admin-ca`、`--public-url https://localhost:9443`、`--allow-writes`、`--allow-sharing` 以及 `--share-url https://localhost:9444` 运行本 Dashboard。所有发布端口仅绑定到 `127.0.0.1`。示例使用自签名 CA 与较宽泛的本地开发 IAM 权限；仅在本地开发时信任导出的 CA，切勿用于生产环境。移除 `--allow-writes`、`--allow-sharing` 与 `--share-url` 可保持 Dashboard 只读。

## 认证配置档案

Dashboard 仅支持两种认证配置档案，且均要求 HTTPS：

- `native`（默认）：独立的原生 IAM 用户使用各自已启用的 IAM access key 与 secret 通过 HTTPS 登录。每个浏览器使用独立会话。Dashboard 默认只读；`--allow-writes` 启用需确认的存储写入/设置，以及受协议保护的原生 IAM 变更。
- `oidc`：独立的 OIDC/STS 用户通过固定 HTTPS 身份提供商登录。管理员配置颁发者（issuer）、客户端 ID、浏览器 HTTPS 源（origin）与回调地址，以及具有独立 CA 信任的实际 S3/Admin HTTPS URL。每个浏览器用户获得各自的服务端颁发 STS 凭据与权限。即使启用 `--allow-writes`，OIDC IAM 管理仍保持只读。

两种配置档案均要求提供 HTTPS `--public-url` 与固定的 HTTPS 存储/管理端点。纯 HTTP 浏览器请求、非 HTTPS 端点和未知旧配置档案都会被拒绝。会话有效期通过 `--session-ttl` 配置，范围为 1 分钟至 24 小时（默认 30 分钟）。

HTTPS 校验采用失败关闭原则。默认使用直接 TLS：提供浏览器 `--tls-cert` 与 `--tls-key`，由 Dashboard 自身终止 HTTPS。如果外部 Gateway 或 Ingress 终止 HTTPS，请通过 `--trusted-proxy` 或 `OPENSTOR_DASHBOARD_TRUSTED_PROXY` 配置实际 ingress pod 或节点源 IP 的逗号分隔 IPv4/IPv6 地址和/或 CIDR 前缀列表，并省略 `--tls-cert`/`--tls-key`，让 Dashboard 在字面 `--address` IP:端口上提供内部纯 HTTP 服务（容器中可显式绑定 `0.0.0.0`）。显式传入的参数会覆盖环境变量。每个条目都会在启动时校验；格式错误、空条目与逗号空段都会被拒绝，且不提供布尔值的信任全部模式。反向代理必须终止 TLS、发送恰好一个 `X-Forwarded-Proto: https`，并保留配置的公共 `Host` 头或发送恰好一个等于配置公共主机的 `X-Forwarded-Host`。来自非受信任对端地址的请求、缺失/`http`/多个转发协议值以及不匹配或多个转发主机值都会被拒绝。转发头绝不会用于 CSRF/源校验；`--public-url`、OIDC 回调地址与安全 Cookie 语义始终基于固定的配置 HTTPS 源，绝不从请求头推导。若同时提供 `--tls-cert` 与 `--tls-key`，即使配置了受信任代理，原有直接 TLS 监听仍然可用。

OIDC 模式需在身份提供商注册回调地址 `<public-url>/api/oidc/callback`。颁发者必须为 HTTPS，且源（origin）必须与存储及管理端点不同。机密客户端的 secret 通过 `--oidc-client-secret-file` 从私有普通文件读取（POSIX 权限，最多 4096 字节）；公共客户端无需设置。

## 参数

Dashboard 通过显式参数配置运行中的服务：

| 参数 | 默认值 | 用途 |
| --- | --- | --- |
| `--auth-mode` | `native` | 选择 `native` IAM 或 `oidc` 登录 |
| `--s3-url` | 必填 | 固定 HTTPS 存储根 URL |
| `--s3-ca` | 未设置 | S3 PEM CA 文件 |
| `--admin-url` | `--s3-url` | 独立 OpenStor 管理根 URL |
| `--admin-ca` | 未设置 | 独立管理 PEM CA 文件 |
| `--public-url` | 必填 | 浏览器 HTTPS 源 |
| `--address` | `127.0.0.1:9090` | 浏览器监听的 IP 字面量与端口 |
| `--tls-cert` | 未配置 `--trusted-proxy` 时必填 | 浏览器 HTTPS 证书 PEM |
| `--tls-key` | 未配置 `--trusted-proxy` 时必填 | 浏览器 HTTPS 私钥 PEM |
| `--trusted-proxy` | 未设置（`OPENSTOR_DASHBOARD_TRUSTED_PROXY`） | 受信任反向代理的逗号分隔 IP 字面量地址和/或 CIDR 前缀列表 |
| `--data-dir` | `$HOME/.openstor-dashboard` | 可写应用数据目录 |
| `--session-ttl` | `30m` | 原生与 OIDC 登录会话有效期（`1m` 至 `24h`） |
| `--allow-writes` | `false` | 启用需确认的存储写入/设置及受协议保护的原生 IAM 变更 |
| `--allow-sharing` | `false` | 启用显式请求的限时下载链接 |
| `--share-url` | 未设置 | 下载链接接收方可访问的 HTTPS S3 根 URL；开启 `--allow-sharing` 时必填 |
| `--archive-dir` | 系统临时目录 | 完整 ZIP 下载的临时目录 |
| `--max-upload-size` | 1 GiB（`1073741824`） | 最大文件字节数（`1` 至 `5368709120`） |
| `--max-archive-size` | 5 GiB（`5368709120`） | 单个归档最大源字节数（`1` 至 `5368709120`） |
| `--version` | | 输出版本并退出 |

仅 OIDC 参数：

| 参数 | 用途 |
| --- | --- |
| `--oidc-issuer` | 固定 HTTPS 身份提供商颁发者 |
| `--oidc-client-id` | 身份提供商客户端 ID |
| `--oidc-ca` | 身份提供商 PEM CA 文件 |
| `--oidc-client-secret-file` | 包含机密客户端 secret 的私有文件 |

管理 URL 为根 URL，不包含 `/openstor/` 或 `/openstor/admin/v3`。当服务端通过 `--admin-address` 暴露独立管理监听器时，Dashboard 使用 `--admin-url` 发起管理请求；`--admin-certs-dir` 用于配置该服务端监听器的独立证书目录。

## 运行时命名与状态

| 项目 | 值 |
| --- | --- |
| Dashboard 环境变量前缀 | `OPENSTOR_DASHBOARD_*` |
| 会话 Cookie | `openstor_dashboard_session` / `__Host-openstor_dashboard_session` |
| OIDC 登录绑定 Cookie | `__Host-openstor_oidc_binding` |
| 默认数据目录 | `$HOME/.openstor-dashboard`（私有权限 `0700`） |
| 归档临时文件前缀 | `openstor-dashboard-archive-*.zip` |
| SDK 应用名 | `openstor-dashboard` |

Dashboard 绝不使用 `OPENSTOR_CLI_*` 变量、CLI 别名配置或共享 CLI 配置卷。会话 Cookie 始终使用 `__Host-` 形式与固定的 Secure/SameSite 语义。所有浏览器请求都必须通过 HTTPS 到达：可以直接通过 Dashboard 监听器的 TLS，或仅来自显式配置的 `--trusted-proxy` 对端且通过已校验的 `X-Forwarded-Proto: https` 与匹配的有效主机到达。

## 原生 IAM 示例

```sh
dashboard --auth-mode native \
  --s3-url https://s3.example.com \
  --admin-url https://admin.example.com \
  --public-url https://dashboard.example.com \
  --address 127.0.0.1:9090 \
  --tls-cert /etc/openstor-dashboard/tls.crt \
  --tls-key /etc/openstor-dashboard/tls.key
```

当存储或管理端点使用私有 CA 时添加 `--s3-ca` 与 `--admin-ca`。仅在需要确认的存储与原生 IAM 变更时使用 `--allow-writes`。

若要让外部 ingress 终止 HTTPS 而不是由 Dashboard 监听器终止，请用受信任 ingress 源地址替换 TLS 参数：

```sh
dashboard --auth-mode native \
  --s3-url https://s3.example.com \
  --admin-url https://admin.example.com \
  --public-url https://dashboard.example.com \
  --address 0.0.0.0:9090 \
  --trusted-proxy 10.0.0.0/8,fd00::/8
```

代理必须保留 `Host: dashboard.example.com`（或设置 `X-Forwarded-Host: dashboard.example.com`）并设置 `X-Forwarded-Proto: https`。

## OIDC 示例

```sh
dashboard --auth-mode oidc \
  --oidc-issuer https://idp.example.com/realms/openstor \
  --oidc-client-id openstor-dashboard \
  --oidc-client-secret-file /run/secrets/openstor-dashboard-oidc-secret \
  --s3-url https://s3.example.com \
  --admin-url https://admin.example.com \
  --public-url https://dashboard.example.com \
  --address 127.0.0.1:9090 \
  --tls-cert /etc/openstor-dashboard/tls.crt \
  --tls-key /etc/openstor-dashboard/tls.key
```

在身份提供商中注册 `https://dashboard.example.com/api/oidc/callback`。省略 `--auth-mode` 时使用默认原生配置档案；部署配方中使用显式参数。源码与发布产物见 [openstor/dashboard 仓库](https://github.com/openstor/dashboard)。

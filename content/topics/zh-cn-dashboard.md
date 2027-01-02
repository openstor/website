+++
title = "OpenStor Console"
description = "使用单一 OpenStor 服务端二进制通过一个原生管理监听器提供的内嵌 OpenStor Console，支持浏览器直连 STS 认证、OIDC PKCE 与反向通道注销、精确源 CORS 以及有界会话。"
+++

OpenStor Console 是 OpenStor 的内嵌浏览器管理前端。它是一个纯 Next.js/React 静态前端，由 OpenStor 服务端自身在 `/openstor/console/` 下提供。不存在独立的 Console 后端、通用 S3 代理、独立 `dashboard` 二进制、独立 Dashboard 镜像或独立 Dashboard 服务发布。旧 Dashboard 路由、Cookie、会话实现以及仓库/镜像部署流程均已移除。

## 单一服务端与一个管理监听器

OpenStor 只发布一个应用、一个服务端二进制和一个服务端镜像：

- `--address`（默认 `:9000`）仅提供 S3、STS、节点间 RPC、健康检查和指标。它绝不提供 Admin API 或 Console 路由。
- `--console-address` 为可选项。设置后会启动一个原生管理监听器，提供 `/openstor/admin/v3/*`、`/openstor/console/` 下的内嵌 Console 静态资源与 SPA 路由、`/openstor/console/api/oidc/*` 下的 OIDC 浏览器路由（`authorize/{provider}`、`callback` 与 `backchannel-logout/{provider}`）、所需的管理健康行为，以及公开运行时引导文档 `GET /openstor/console/runtime-config.json`。在该监听器上，`GET /` 与 `HEAD /` 会重定向到 `/openstor/console/`；其他未知路径返回未找到。
- `--console-certs-dir` 可选地为管理监听器提供独立 TLS 密钥/证书目录。它要求同时设置 `--console-address`；省略时管理监听器使用 `--certs-dir` 或监听器配置的 TLS 行为。
- 管理监听器端口必须不同于 `--address`。未设置 `--console-address` 时，不存在管理监听器、Admin API 或内嵌 Console，也没有单端口 Admin 回退路径。
- 旧 Admin 监听器参数不再接受，也不提供兼容路由或别名。

`GET /openstor/console/runtime-config.json` 无需认证并返回 `Cache-Control: no-store`。它只包含经过校验的 Admin/S3/STS 公共源、请求的会话有效期、部署标识、版本/发布数据以及非敏感能力信息；不包含凭据，也不是代理。前端必须在构造 STS/S3/Admin 客户端或预签名器之前等待该文档。仅当会话有效期（`sessionDurationSeconds`）缺失、格式错误、非整数或超出范围时，前端才回退到 `3600` 秒（绝不回退到 `43200` 秒）。若 Admin/S3/STS 公共源缺失或无效，前端会报错拒绝引导配置，绝不将管理端点替换为 S3/STS 地址；失败的引导请求不会被缓存，后续调用会重新发起请求。

管理监听器上的其他路径均返回未找到。管理监听器不挂载 S3 CORS 中间件，不提供 `/crossdomain.xml`、存储处理器、内部节点路由或任意 Console JSON 代理。

## 启用 Console

直接 TLS 单节点服务端示例：

```sh
openstor server --address ":9000" \
  --console-address ":9001" \
  --certs-dir /etc/openstor/certs/s3 \
  --console-certs-dir /etc/openstor/certs/console \
  /data
```

配合 `OPENSTOR_CONSOLE_PUBLIC_URL=https://console.example.com` 与 `OPENSTOR_CONSOLE_S3_PUBLIC_URL=https://s3.example.com`，浏览器 Console 位于 `https://console.example.com/openstor/console/`，Admin API 使用同一管理源，S3/STS 请求则直连 S3/STS 源。公共 URL 必须是无路径、查询、片段或用户信息的纯源。

本地环回体验请使用 [Docker Compose 快速开始](/topics/zh-cn-quickstart/)。所有发布端口仅绑定 `127.0.0.1`，内嵌 Console 通过同一服务端容器在 `https://localhost:9445/openstor/console/` 提供。

## 配置与故障关闭传输

| 环境变量 | 默认值 | 用途 |
| --- | --- | --- |
| `OPENSTOR_CONSOLE_PUBLIC_URL` | 推导出的管理源 | 固定的浏览器 Admin/Console 公共源，用于浏览器、OIDC 重定向与 S3/STS CORS |
| `OPENSTOR_CONSOLE_S3_PUBLIC_URL` | 推导出的 S3 监听器源 | 浏览器可直接访问的 S3/STS 源，用于前端直连请求与预签名链接 |
| `OPENSTOR_CONSOLE_SESSION_DURATION` | `3600` | 默认请求的临时会话有效期（秒），允许范围 `900`–`43200` |
| `OPENSTOR_CONSOLE_TRUSTED_PROXIES` | 未设置 | 可选的逗号分隔字面 IPv4/IPv6 地址或 CIDR 前缀的受信任反向代理列表 |
| `OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT` | `64` | 每个父级允许的活跃未过期 STS 凭据上限，允许范围 `1`–`1024` |

Console 只读取这些 `OPENSTOR_CONSOLE_*` 与 IAM 会话上限配置。不读取任何旧 Dashboard、CLI 别名或 RustFS 前缀环境变量，也不接受或迁移旧 Dashboard Cookie 与配置。

传输与凭据保护采用故障关闭原则：

- 仅当两个监听器都绑定字面环回 IP 时才允许使用默认 root 凭据。
- 非环回 Console 必须使用直接 TLS，或配置显式受信任代理并携带恰好一个 `X-Forwarded-Proto: https` 且匹配固定公共主机。
- `OPENSTOR_CONSOLE_TRUSTED_PROXIES` 只接受字面 IP 地址与 CIDR 前缀；格式错误、空条目与空段均被拒绝。不提供布尔值的信任全部模式。来自非受信任对端的请求、缺失/`http`/多个 `X-Forwarded-Proto` 值以及不匹配或多个 `X-Forwarded-Host` 值都会被拒绝。
- 转发头绝不用于推导公共源、OIDC 回调或 CORS 允许列表。
- 仅当 Console 与 S3/STS 公共端点都是经过校验的字面环回 URL 且端口与配置完全匹配时才允许 HTTP。非环回部署必须使用 HTTPS。

## 原生登录与浏览器直连 STS

服务端不对 S3 或 Admin 流量做代理。浏览器代码使用短期 STS 凭据和 SigV4 直接访问真实 S3/STS 与 Admin 端点：

1. 用户在原生登录页输入长期 root 或 IAM 凭据。
2. 浏览器使用该凭据向 S3/STS 端点签名一次 STS `AssumeRole`。长期密钥只存在于登录内存中，绝不存储。
3. 服务端签发有界有效期临时凭据集（`AccessKeyId`、`SecretAccessKey`、`SessionToken`、`Expiration`）。后续 Console 请求不再发送长期密钥。
4. 浏览器使用临时凭据直接通过 SigV4 访问 S3/STS 与同源 Admin API。不存在 Console 凭据代理、SDK 自客户端或第二套 Console Cookie 会话。

根凭据派生临时凭据仅通过显式类型化 root 分支保留所有者权限。所有者能力与任何内联会话策略以显式 Deny 与正向 Allow 语义求交集，并覆盖 S3、Admin 与服务账号操作。root 绝不写入 IAM 用户映射，外部或 OIDC 声明也不能创建 root 标记。临时凭据和服务账号凭据不能继续签发临时凭据。

### 会话存储与清理

- 原生 root 所有者临时凭据仅存于内存，完整文档重新加载、浏览器重启或会话恢复时清除。重新加载或重启后需要重新登录。
- 原生 IAM 与 OIDC 临时凭据仅使用 `sessionStorage`。浏览器会话恢复可能恢复尚未过期的非 root 会话。
- 绝不将 SecretAccessKey 或 SessionToken 写入持久化的 `localStorage` 或 `IndexedDB`。持久化浏览器存储只能保存非敏感的端点与界面偏好。
- 会话键按 Console 路由与 API/S3/STS 端点隔离。绝不从持久化存储接受长期 root 密钥。
- 浏览器在精确注销、当前会话收到 `ExpiredToken` 或 `InvalidAccessKeyId`、计时器到期、记录损坏以及部署变化时清理状态。
- 请求前与计时器都会检查过期，包括空闲标签页恢复可见时。过期的标签页或响应会在清理或注销前比较完整会话身份，避免使更新的登录失效。
- 交互式注销会先快照当前凭据，尽力通过签名请求执行精确自我撤销，并在 `finally` 中清理浏览器状态。失败或离线撤销会如实报告；过期仍是最终授权边界。

### 统一有效期规则

原生 `AssumeRole` 与直接 `AssumeRoleWithWebIdentity` 使用同一有效期契约：

- 默认 `3600` 秒。
- 允许范围 `900`–`43200` 秒。
- 超出范围的值会以类型化错误拒绝，不存在隐式截断，也不提供通用七天例外。
- 省略 WebIdentity 有效期时使用 `3600` 秒，而不是 ID token 的剩余有效期。被修改的直连客户端也不能超过相同的服务端强制上限。
- `OPENSTOR_CONSOLE_SESSION_DURATION` 默认 `3600`，接受相同的 `900`–`43200` 范围，并通过运行时引导文档交付前端。
- OIDC 回调始终提供有界有效期，最终过期时间为配置的有效期与已验证 ID token 过期时间的较早者。
- 会话过期后必须重新登录，不会静默刷新长期密钥。

### 活跃会话上限

`OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT` 默认 `64`，允许范围 `1`–`1024`。它按父级限制活跃且未过期的临时凭据，覆盖 root、每个原生 IAM 父级以及每个 OIDC 虚拟父级，并同时适用于 Console 与通用 STS API 调用方。签发在持有父级变更锁时统计权威活跃记录，准入前清理过期条目，达到上限时以类型化可重试限流错误拒绝。绝不驱逐最旧会话或静默撤销无关客户端。精确撤销与父级撤销会立即释放容量。

### 版本化身份、撤销与分布式一致性

系统在既有 IAM 身份与映射策略记录中维护一套版本化临时凭据注册表，不存在 Console 会话表或第二套凭据存储。每条身份记录凭据类型、`ParentKind`（`root`、`iam`、`oidc`）、`ParentEpoch`、每次签发随机生成且不同于 `SessionToken` 的 `SessionGeneration`，并在适用时记录 OIDC 提供商 ID/`ProviderRevision`/可选 `sid`/签发时间。缺少必需类型、代次或世代字段的记录一律故障关闭。

- 所有签发、父级密钥/状态变更、父级删除与父级范围撤销都使用元数据命名空间下按哈希父级键获取的父级范围分布式锁。普通 S3 请求授权不获取分布式锁。
- 持有父级锁时，服务端重新读取权威父级、重新校验已认证密钥/当前状态、统计活跃子凭据、以当前代次和新世代持久化子凭据，并在返回成功前再次检查。
- root 在 IAM 配置命名空间中只有一个小的代次元数据记录，而不是另一套会话注册表。密钥轮换、禁用、删除/重建以及显式事件撤销会轮换代次；OIDC 提供商配置变化会轮换 `ProviderRevision`。
- 精确自我撤销使用 `POST /openstor/admin/v3/revoke-tokens/self`。目标从已认证 STS 凭据与完整会话令牌推导，绝不来自用户提供的访问密钥。非管理员会话只能撤销自身。
- 父级/提供商范围撤销使用 `POST /openstor/admin/v3/revoke-tokens/{provider}` 并显式限定作用域。跨用户范围需要更广泛 Admin 授权：root 范围、带父级查询或父级访问密钥的 `iam` 范围，或带 `providerId` 的 `oidc` 范围。
- 撤销原语删除精确身份与映射策略、补偿部分写入并使两个映射失效。精确删除/补偿匹配访问密钥加 `SessionGeneration`，因此延迟的旧消息即使在同一代次下复用访问密钥也无法删除后继会话。
- 专用节点失效通知携带访问密钥、`SessionGeneration` 以及适用的父级代次/提供商标识。每个节点即使持久化对象已不存在也会清除该世代；普通用户与服务账号绝不会经由该路径删除。
- 节点错误在有限超时与重试下聚合；持久化记录不存在时本地清理仍然成功。只有在节点确认后才报告集群范围撤销完成；部分或失败撤销绝不报告为集群范围成功。
- 在健康同步节点上，撤销与父级/提供商变化会立即使匹配会话失效。无法取得最新权威 IAM 状态的分区节点可能继续接受已缓存且未过期的会话，直到重新连接并协调或会话过期。这是有界陈旧接受窗口，并非立即全局撤销。若尝试进行必需的权威查询但其锁/读取/法定数量失败，授权故障关闭。
- 认证独立于清理，立即拒绝过期凭据。惰性周期清理从磁盘与两个映射中删除过期身份和映射策略，并记录可观测的失败与重试。即使物理删除失败，启动时也绝不加载过期身份。物理回收是尽力而为且可观测的，过期始终是硬性安全边界。

## OIDC 浏览器登录

管理监听器基于既有 `identity_openid` 提供商配置提供一套原生 OIDC 浏览器流程：

- 使用授权码与 PKCE S256、随机 `state`、OIDC `nonce`、精确重定向匹配，以及绑定 `OPENSTOR_CONSOLE_PUBLIC_URL` 的一次性限时事务。
- 服务端执行授权码交换，并在调用既有 STS WebIdentity 实现前验证 ID token 签名、issuer、audience、`azp`、nonce 与时间。直连 `AssumeRoleWithWebIdentity` 使用相同的 issuer/audience 校验；仅通过共享 JWKS 的有效签名不足。
- 回调通过 URL fragment 一次性返回临时凭据集，浏览器立即消费并使用 `history.replaceState` 移除该片段。原始 ID token、refresh token 与客户端密钥绝不进入浏览器存储。
- 外部父级声明在所有者或撤销授权中被忽略。OIDC 身份使用类型化 OIDC 虚拟父级，该父级由抗碰撞的 issuer/client/subject 命名空间加提供商 ID 与 `ProviderRevision` 构成；原始 subject 或 `parent=root` 不能创建所有者权限或与原生父级碰撞。
- OIDC 回调重定向 URL 为 `<OPENSTOR_CONSOLE_PUBLIC_URL>/openstor/console/api/oidc/callback`。
- 交互式注销仅执行签名的精确自我撤销（`POST /openstor/admin/v3/revoke-tokens/self`）与本地会话清理。未实现 RP 发起的注销；身份提供商发起的撤销由下方的反向通道注销（Back-Channel Logout）处理。

### OIDC Back-Channel Logout 1.0

实现完整支持依赖方 Back-Channel Logout 1.0：

- `POST /openstor/console/api/oidc/backchannel-logout/{provider}` 仅接受 `application/x-www-form-urlencoded`，请求体有界且恰好包含一个 `logout_token`。该端点面向身份提供商公开，通过 Logout Token 而非浏览器 Cookie 或 Admin 签名认证，并设有严格限流与请求体限制。
- Logout Token 按类 ID token 的 JWT 使用提供商受信任算法与 JWKS 校验：精确配置的 `iss`、包含 OpenStor 客户端 ID 的 `aud`、有效且短期的 `iat`/`exp`、必需 `jti`、包含 `http://schemas.openid.net/event/backchannel-logout` 成员且该成员值也是 JSON 对象的 `events` JSON 对象，并且不含 `nonce`。允许未知声明与事件成员。存在时可接受 `typ=logout+jwt` 但不强制要求。null、标量、数组或其他非对象事件成员值会在任何撤销或重放提交之前被拒绝。
- 令牌必须包含 `sub`、`sid` 或两者。存在 `sub` 时，服务端推导与签发时相同的 issuer/client/subject 虚拟父级；两者同时存在时必须一致匹配。未知或已撤销会话属于幂等成功。
- 服务端按已验证提供商加 `sub` 推导的虚拟父级和/或 `sid`，从既有 OIDC 身份注册表选择匹配记录，再应用 `iat` 签发时间谓词。每条被选记录只执行精确访问密钥加 `SessionGeneration` 清除与节点失效原语。反向通道注销绝不调用父级/提供商范围撤销，也不轮换 `ParentEpoch` 或 `ProviderRevision`。延迟注销不能撤销更新的登录、其他 subject 或不匹配的 `sid`。
- 有界且会过期的本地 `jti` 重放缓存会原子预留进行中的注销，并仅在 peer 失效通知成功后提交；部分失败时释放预留以便重试。跨节点重复请求通过按精确代际匹配的删除保持幂等。它只是重放元数据，不是另一套凭据或会话注册表。
- 只有本地清除、节点失效通知与重放提交全部成功后才返回 `partial: false` 的 `200 OK`（对已提交 `jti` 的幂等重试返回 `duplicate: true, partial: false` 的 `200 OK`）。无效请求或 Logout Token 校验失败返回 `400 Bad Request`，非 POST 请求返回 `405 Method Not Allowed`（带 `Allow: POST`）。重复注销仍在进行中、本地会话清除发生瞬时失败或节点失效部分失败时均返回 `503 Service Unavailable`（带 `Retry-After: 1` 和 `partial: true`；节点失效失败的响应体还包含 `peerErrors`，并释放预留且不提交重放标记以便重试）。超过每客户端 IP 限流阈值时返回 `429 Too Many Requests` 并带 `Retry-After: 1`。所有响应均使用 `Cache-Control: no-store`。内部部分失败绝不报告为成功的集群范围撤销。
- 已禁用提供商此前受信任时，仍继续接受正确签名的注销以撤销旧会话，完成下线；该路径绝不签发新凭据。每个历史校验配置（提供商 ID、issuer、客户端 ID/audience、允许算法与 JWKS）会保留到该修订签发的身份不可能再未过期，再加上可接受 Logout Token 的过期/时钟偏差窗口——每次禁用或修订后至少 **43200 秒加令牌窗口**。近期使用或容量驱逐都不能缩短保留期。历史配置只授权撤销，绝不用于签发或当前 `ProviderRevision` 授权。

## 浏览器存储与 CORS

浏览器存储遵循上述会话规则：root 临时凭据仅存内存；IAM 与 OIDC 临时凭据仅用 `sessionStorage`；持久化存储不含密钥。浏览器在请求前与计时器上检查过期（包括可见性变化），并清理过期或损坏会话。

Console 的 S3/STS 跨源请求仅对精确序列化的 `OPENSTOR_CONSOLE_PUBLIC_URL` 源启用：

- 非环回部署必须使用 HTTPS。仅当 Console 与 S3/STS 公共端点都是经过校验的字面环回 URL 且端口与配置精确匹配时才允许 HTTP。
- 源匹配必须精确，不存在通配符、后缀匹配、接受 `null` 或任意反射源。
- 只允许必需的 S3/STS 方法与完整的 SDK/SigV4 请求头允许列表，包括 `Authorization`、`X-Amz-Date`、`X-Amz-Security-Token`、`X-Amz-Content-Sha256` 以及必需的内容/校验和/元数据/范围/复制请求头。当来源未配置或不匹配，或任意请求方法/请求头不被允许时，预检 `OPTIONS` 返回 `403 Forbidden`；通过时返回 `204 No Content` 并回显具体的允许请求头名称（对 `x-amz-meta-*`、`x-amz-bucket-object-lock-*` 与 `x-openstor-*` 前缀逐一展开回显，而非返回字面通配符）。
- 只暴露界面消费的响应头，包括所需的 ETag/版本/请求 ID/Object Lock 响应头，并在非预检响应上将具体的 `x-amz-meta-*` 与 `x-amz-checksum-*` 响应头动态追加到 `Access-Control-Expose-Headers`。响应正确设置 `Vary: Origin`。
- 不启用带凭据 Cookie 的 CORS；Authorization 头 SigV4 不需要 Cookie 凭据。
- Admin 与 Console 在管理监听器上同源。管理监听器不挂载 S3 CORS 中间件，也不提供 `/crossdomain.xml`。

## 保留与移除的前端功能

Console 源自 `rustfs/console` `v0.1.52` 提交 `dea797f2e4e38a1295a9612aef96d7b9d3dacda7`，在独立 `openstor/console` 仓库中维护为 OpenStor 品牌纯 Next.js/React 静态前端。OpenStor 不采用 RustFS 运行时模块或依赖。保留署名、`LICENSE`、`NOTICE`、`CREDITS`、版权头与源码来源证明。

保留功能包括：

- 原生 root/IAM/OIDC 登录、有界会话生命周期与注销。
- 存储桶与对象浏览、上传/下载、分片上传、复制/重命名/删除与版本历史。
- IAM 用户、用户组、策略、绑定与服务账号。
- 存储桶策略、版本控制、生命周期（lifecycle，含过期与转储到已配置的 ILM 远端层）与标准 S3 Object Lock（Governance/Compliance 保留与 Legal Hold）。要管理生命周期规则，请从侧栏进入 **Lifecycle**，再选择存储桶。对象锁定在存储桶设置中单独配置。
- 存储桶通知（Webhook `QueueConfiguration`）、远端目标（ILM 与复制）、复制规则、归档对象的 `RestoreObject` 以及对象事件保留（event hold）。远端目标与复制要求 Erasure 后端，且源桶与目标桶都必须开启版本控制。
- OpenStor API 支持的预签名共享、ZIP/下载、设置与诊断。

移除的功能与界面包括 license/企业功能、外部 KMS/KES/SSE、站点复制/联邦、向量/表目录、RustFS 专有存储池操作、迁移工作流、Admin V4/V5 运行时或能力调用以及不受支持的响应模式。复制（replication）、ILM 与 OpenStor event hold 同时由 OpenStor CLI、Admin API、S3 API 和内嵌 Console 管理，两端能力保持一致。Console 直接展示服务端 S3/Admin 错误响应。

前端能力模型来自真实 OpenStor Admin/S3 响应，而非 RustFS 功能开关。Console 仅使用 `/openstor/admin/v3/*`。

## 部署拓扑

部署一个 OpenStor 服务端 StatefulSet 或服务端实例，并通过 `--console-address`（及可选 `--console-certs-dir`）启用可选管理监听器。不要部署独立的 Console/Dashboard 工作负载、镜像、边车或后端引导容器。Kubernetes 中，OpenStor Helm Chart 仍是单一 StatefulSet；当副本数乘以存储池数大于 1 时，通过专用于 pod 0 的 Service 暴露管理监听器，使 OIDC 事务与浏览器管理请求稳定到达同一个管理监听器，不要把管理监听器负载均衡到任意 Pod。S3 监听器保持常规 Service 与负载均衡拓扑。管理监听器独立于 S3 Service 端口，不继承 S3 CORS 或存储路由。

在任意 ingress 后保留配置的公共源与 TLS/代理主机语义。管理监听器必须看到配置的公共主机；若由受信任代理终止 TLS，则必须来自受信任对端且携带恰好一个 `X-Forwarded-Proto: https`。S3/STS 必须在 `OPENSTOR_CONSOLE_S3_PUBLIC_URL` 对浏览器可达；Admin/Console 必须在 `OPENSTOR_CONSOLE_PUBLIC_URL` 可达。

## 构建、嵌入与发布来源证明

Console 前端以 `basePath=/openstor/console` 构建 Next.js 静态导出，并生成包含 `index.html`、`provenance.json`、`sbom.json`、`THIRD_PARTY_NOTICES.txt`、`LICENSE`、`NOTICE`、`CREDITS` 以及 `licenses/` 下内置字体 OFL 许可文本的 `openstor-console-<tag>.zip`。OpenStor 构建使用固定的版本、URL 与 SHA-256 记录消费该归档，不存在浮动 `latest` 输入。获取时校验 SHA-256、安全归档成员、预期文件与 `index.html`；任何失败都会中止构建。资源解压到生成的嵌入静态目录，并通过 `//go:embed all:static` 编译进服务端二进制。

每个平台构建使用相同的 Console 资源标识。OpenStor 发布清单与证据记录 Console 源码提交、源码标签与资源 SHA-256。OpenStor 与 `openstor-cli` 保留各自的应用发布流程；Console 静态资源标识是额外证据，不是第三个运行时应用或镜像。独立 Dashboard 镜像、服务部署与三方运行时发布门禁均已移除。

发布证据要求见[发布验证](/topics/zh-cn-releasing/)，本地运行带内嵌 Console 的服务端示例见 [Docker Compose 快速开始](/topics/zh-cn-quickstart/)。

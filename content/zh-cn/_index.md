+++
title = "OpenStor"
template = "index.html"
[extra]
body_class = "homepage"
sectionid = "homepage"

[extra.hero]
eyebrow = "开源 S3 兼容对象存储"
subtitle = "支持 IAM、OIDC 与多存储池扩展的纠删码对象存储"
description = "OpenStor 是使用 Go 编写的 Apache-2.0 许可 S3 兼容对象存储服务端。既可在本地运行单节点 FS 服务，也可部署使用 4–16 盘纠删集的分布式 Erasure 集群，支持本地加密、IAM 与 OIDC、生命周期、复制以及 Webhook 通知。"
primary_button_text = "开始使用"
primary_button_url = "/topics/zh-cn-quickstart/"
secondary_button_text = "Kubernetes 与 Helm"
secondary_button_url = "/topics/zh-cn-charts/"
tertiary_button_text = "查看文档"
tertiary_button_url = "/topics/zh-cn/"
badges = [
  "Apache-2.0",
  "S3 API + AWS SigV4",
  "4–16 盘纠删集",
  "本地 SSE-S3 / SSE-C",
  "命名空间级 Helm Chart",
  "MinIO 迁移路径",
]

[extra.quickstart]
eyebrow = "全栈快速开始"
title = "使用 Docker Compose 启动带内嵌 Console 的 OpenStor"
note = "仅用于本地开发：从快速开始页下载 compose.full.yaml、.env.example 与初始化脚本，替换密钥占位符，并信任生成的开发 CA。发布端口仅绑定到 127.0.0.1。"
command = '''cp .env.example .env  # 在 .env 中设置强密钥
docker compose -f compose.full.yaml up -d
docker compose -f compose.full.yaml cp certs-init:/certs/ca.crt ./openstor-local-ca.crt'''
endpoint_note = "信任本地 CA 后打开 https://localhost:9445/openstor/console/ · S3 https://localhost:9444 · Admin https://localhost:9445"
link_text = "服务端 + Console 快速开始"
link_url = "/topics/zh-cn-quickstart/"
dashboard_link_text = "Console 指南"
dashboard_link_url = "/topics/zh-cn-dashboard/"

[extra.release]
title = "最新版本"
heading = "本次发布的新特性"
description = "纠删码、安全、Kubernetes 与迁移相关的发布说明发布在 GitHub 上。"
link_text = "查看版本发布"
link_url = "https://github.com/openstor/openstor/releases"

[[extra.release_cards]]
eyebrow = "存储"
title = "单节点 FS 与分布式 Erasure"
description = "使用静态端点的分布式 Erasure 支持多个服务端存储池。对象在 4–16 盘纠删集内通过校验分片和校验和保护。"
link_text = "分布式部署"
link_url = "/topics/zh-cn-distributed/"

[[extra.release_cards]]
eyebrow = "安全与身份"
title = "IAM、OIDC、STS 与本地加密"
description = "原生 IAM 与 OIDC、服务账号、临时凭据，以及基于本地主密钥的 SSE-S3 与 SSE-C 加密。"
link_text = "加密指南"
link_url = "/topics/zh-cn-security/"

[[extra.release_cards]]
eyebrow = "Kubernetes"
title = "命名空间级 Helm Chart"
description = "部署一个 StatefulSet、headless 与客户端 Service，以及可选的 PodDisruptionBudget。无需 CRD、Operator，也不会隐式创建存储桶和用户。"
link_text = "Chart 指南"
link_url = "/topics/zh-cn-charts/"

[extra.capabilities_intro]
eyebrow = "核心能力"
title = "面向对象存储工作负载的核心特性"
description = "从单节点 FS 到多存储池 Erasure，围绕 S3 运维构建。"

[[extra.capabilities]]
eyebrow = "纠删码"
title = "Reed-Solomon 对象保护"
description = "每个对象写入一个纠删集，包含数据分片、校验分片以及 HighwayHash 校验和。只要仍有足够多的健康分片，修复流程即可重建缺失或损坏的分片。"
highlights = ["每个纠删集 4–16 盘", "HighwayHash 校验和"]
icon = "erasure"
link_text = "阅读纠删码指南"
link_url = "/topics/zh-cn-erasure/"

[[extra.capabilities]]
eyebrow = "接口"
title = "S3 API 与原生客户端"
description = "可使用任何支持 AWS SigV4 的 S3 客户端，包括 AWS CLI、各类 SDK 和 rclone，也可使用本项目的 CLI 与 Go SDK。"
highlights = ["AWS SigV4", "openstor-cli + Go SDK"]
icon = "clients"
link_text = "CLI 与 SDK"
link_url = "/topics/zh-cn-cli-sdk/"

[[extra.capabilities]]
eyebrow = "身份"
title = "IAM、OIDC 与 STS"
description = "原生 IAM 与 OIDC、服务账号、通过 STS 获取的临时凭据，以及多租户隔离。"
highlights = ["原生 IAM + OIDC", "STS 临时凭据"]
icon = "identity"
link_text = "身份指南"
link_url = "/topics/zh-cn-multi-user/"

[[extra.capabilities]]
eyebrow = "运维"
title = "指标、健康检查与生命周期"
description = "Prometheus 指标、存活与集群健康探测、生命周期与 ILM、复制、对象锁定、配额以及 Webhook 通知。"
highlights = ["Prometheus 指标", "Webhook 通知"]
icon = "operations"
link_text = "运维指南"
link_url = "/topics/zh-cn-metrics/"

[extra.why_intro]
eyebrow = "为什么选择 OpenStor"
title = "具有明确故障域的对象存储"
description = "开源可控，纠删行为可预测，配置采用 fail-closed 策略。"

[[extra.why]]
title = "Apache-2.0 许可，使用 Go 编写"
description = "服务端、CLI 与 Go SDK 均为开源。容器镜像面向 Linux amd64 与 arm64 构建，服务端也提供主机二进制文件。"

[[extra.why]]
title = "可计算的故障域"
description = "读取需要 N−P 个健康分片；写入通常需要 N−P 个，当数据分片与校验分片数量相等时需再多一个。冗余规划应按纠删集计算，而不是按整个部署的节点百分比估算。"

[[extra.why]]
title = "明确且 fail-closed 的配置"
description = "未知配置项会直接失败，而不是被静默忽略。拓扑来自端点参数，Helm Chart 也会拒绝服务端无法初始化的布局。"

[extra.kubernetes]
eyebrow = "Kubernetes"
title = "命名空间级 Helm Chart，而非 Operator"
description = "使用 StatefulSet 与静态端点拓扑在 Kubernetes 上部署 OpenStor。Chart 要求 Kubernetes 1.27+、Helm 3+，以及能为每块盘提供一个 PersistentVolume 的 StorageClass。"

[[extra.kubernetes_cards]]
title = "拓扑"
description = "server.replicas、server.pools 与 server.drivesPerNode 会渲染为端点参数；遇到无效的纠删集布局时 Chart 会直接失败。"

[[extra.kubernetes_cards]]
title = "存储"
description = "每块盘对应一个 PersistentVolumeClaim。StatefulSet 使用 Kubernetes 1.27 或更高版本提供的 persistentVolumeClaimRetentionPolicy。"

[[extra.kubernetes_cards]]
title = "TLS 与域名访问"
description = "tls.enabled 从 Secret 挂载证书，server.domain 设置 OPENSTOR_DOMAIN 以支持虚拟主机风格的存储桶访问。"

[[extra.kubernetes_cards]]
title = "运维期变更"
description = "StatefulSet 的 updateStrategy 为 OnDelete。确认仲裁状态正常后，应有计划地以维护操作方式重启 Pod。"

[extra.kubernetes_cta]
title = "本地、多存储池与生产部署路径"
description = "从 Chart 指南入手，了解 root 凭据、持久化、TLS、域名访问、升级与扩容。"
primary_text = "阅读 Chart 指南"
primary_url = "/topics/zh-cn-charts/"
secondary_text = "Kubernetes 概览"
secondary_url = "/topics/zh-cn-kubernetes/"

[extra.documentation]
eyebrow = "文档"
title = "面向开发者与运维人员的操作指南"
description = "指南覆盖安装、部署拓扑、安全、存储桶功能以及运维期操作。"

[[extra.documentation_cards]]
title = "文档"
description = "涵盖 Docker、纠删码、分布式部署、IAM、加密、生命周期、复制、指标等内容的操作指南。"
button_text = "按主题浏览文档"
button_url = "/topics/zh-cn/"

[[extra.documentation_cards]]
title = "Kubernetes 与 Helm"
description = "安装命名空间级 Helm Chart，规划存储池与磁盘，配置 TLS 与域名访问，并安全地扩展容量。"
button_text = "阅读 Chart 指南"
button_url = "/topics/zh-cn-charts/"

[[extra.documentation_cards]]
title = "迁移"
description = "使用独立迁移工具及其 fail-closed 安全检查，将受支持的 MinIO Erasure XL 部署迁移到 OpenStor OSXL 1.0。"
button_text = "迁移指南"
button_url = "/topics/zh-cn-migrator/"

[[extra.documentation_cards]]
title = "CLI 与 SDK"
description = "使用 openstor-cli 或 OpenStor Go SDK 管理存储桶与对象，并连接任意 S3 兼容客户端。"
button_text = "CLI 与 SDK"
button_url = "/topics/zh-cn-cli-sdk/"

[[extra.documentation_cards]]
title = "OpenStor Console"
description = "使用由单一 OpenStor 服务端管理监听器提供的内嵌浏览器 Console，支持浏览器直连 STS、OIDC PKCE、精确源 CORS 与有界会话。"
button_text = "Console 指南"
button_url = "/topics/zh-cn-dashboard/"

[extra.cta]
title = "准备好运行 OpenStor 了吗？"
description = "先使用服务端 + 内嵌 Console 的 Docker Compose 快速开始在本地启动，然后浏览文档与 GitHub 源码。"
primary_text = "开始使用"
primary_url = "/topics/zh-cn-quickstart/"
secondary_text = "在 GitHub 上查看"
secondary_url = "https://github.com/openstor/openstor"
+++

+++
title = "Kubernetes 部署"
description = "使用 namespaced Helm Chart 在 Kubernetes 上部署 OpenStor，并了解拓扑、扩容、升级与迁移要点。"
+++

OpenStor 提供 namespaced 范围的 Helm Chart，不提供 Kubernetes Operator。服务端使用静态端点参数保存拓扑，数据布局记录在磁盘上，因此 Chart 直接部署 StatefulSet 等资源，不需要 CRD。

## 部署

1. 按[Helm Chart 指南](/topics/zh-cn-charts/)创建 root 凭据 Secret 并安装 Chart。默认值部署 4 节点、每节点 1 块盘。
2. 首次启动前确定拓扑：`server.replicas`、`server.pools`、`server.drivesPerNode` 决定纠删码集合。已初始化的 pool 不能原地调整，只能追加新 pool 扩容。
3. 在 `persistence` 中配置 StorageClass 和磁盘大小；需要 HTTPS 时设置 `tls.enabled` 并提供通配符证书 Secret，或启用 `tls.certManager` 并显式配置 `dnsNames`。Chart 管理的内部 CA 使用 `mode: selfSigned`；已有内部 `Issuer`/`ClusterIssuer` 则通过 `tls.certManager.issuerRef` 引用。公共 ACME 证书在外部 Gateway/Ingress 终结，不在内部 StatefulSet Pod 上签发。证书 SAN 必须包含所有面向浏览器的 S3/Console 主机名以及所需的 Pod DNS 名称。
4. 通过 Ingress 或负载均衡暴露客户端 Service 时保留原始 `Host` 和路径，确保 AWS SigV4 签名有效。需要 `bucket.example.com` 形式的 virtual-host 访问时设置 `server.domain`；path-style 访问仍然可用。
5. 可选地在同一 StatefulSet 上通过原生 `--console-address` 管理监听器启用内嵌 Console；不要部署独立的 Console 或 Dashboard 工作负载或镜像。必须同时设置 `console.publicURL` 与浏览器直连的 S3/STS 源 `console.s3PublicURL`。当副本数乘以存储池数大于 1 时，通过专用于 pod 0 的 Service 暴露管理监听器，使浏览器 OIDC 事务与管理请求稳定到达同一个监听器。

## 验证与维护

使用 `openstor-cli` 或任意 S3 客户端访问客户端 Service，验证建桶、上传、下载、校验和与列举。分布式集群可通过 `/openstor/health/cluster` 与 `/openstor/health/cluster/read` 检查读写仲裁。

Chart 默认使用 StatefulSet `updateStrategy: OnDelete`，因为分布式部署要求所有节点版本一致且没有滚动升级流程。升级和扩容都应作为维护操作，确认仲裁后逐 Pod 重启。

## 从 MinIO 迁移

Chart 不包含迁移工具。当前支持矩阵要求离线、全集群一次性迁移，且多节点部署下每个 Pod 只能看到本节点磁盘，无法用单 Pod 的 initContainer 完成全集群转换。详见[迁移指南](/topics/zh-cn-migrator/)与[Helm Chart 文档](/topics/zh-cn-charts/)。

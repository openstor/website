+++
title = "指标"
description = "OpenStor 服务器通过端点暴露监控数据，监控工具可从这些端点采集数据。本文档列出了监控端点及相关文档。"
+++

## OpenStor 监控指南

OpenStor 服务器通过端点暴露监控数据，监控工具可从这些端点采集数据。本文档列出了监控端点及相关文档。

### 健康检查探针

OpenStor 服务器提供两个无需认证的健康检查端点：存活探针用于指示服务器是否响应，集群健康探针用于检查服务器是否可以下线维护。

- 存活探针位于 `/openstor/health/live`
- 集群健康探针位于 `/openstor/health/cluster`

有关如何使用这些端点的更多信息，请参阅 [OpenStor 健康检查指南](/topics/zh-cn-healthcheck/)。

### Prometheus 探针

OpenStor 允许从任意单个节点读取整个集群的指标。这使得可以跨所有服务器采集一个 OpenStor 实例的指标；因此，即使实例位于负载均衡器之后，也无需了解各个节点的具体地址即可完成指标采集。集群范围的指标可通过以下地址读取：
`<Address for OpenStor Service>/openstor/v2/metrics/cluster`。

额外的节点级指标（包括额外的 Go 指标或进程指标）暴露在以下地址：
`<Address for OpenStor Node>/openstor/v2/metrics/node`。

要使用该端点，请配置 Prometheus 从此端点抓取数据。有关如何配置和使用 Prometheus 监控 OpenStor 服务器的更多信息，请参阅[如何使用 Prometheus 监控 OpenStor 服务器](/topics/zh-cn-prometheus/)。

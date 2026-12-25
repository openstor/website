+++
title = "如何使用 Grafana 监控 OpenStor 服务器"
description = "无论指标存储在何处，Grafana 都能帮助你查询、可视化、告警并理解你的指标。与团队一起创建、探索和共享仪表盘，培育数据驱动的文化。"
+++

[Grafana](https://grafana.com/) 让你无论指标存储在何处，都能查询、可视化、告警并理解这些指标。与团队一起创建、探索和共享仪表盘，培育数据驱动的文化。

## 前置条件

- 已按照[此文档](/topics/zh-cn-prometheus/)中的说明配置好 Prometheus 和 OpenStor。
- 已按照[此处](https://grafana.com/grafana/download)的说明安装 Grafana。

## OpenStor Grafana 仪表盘

使用我们在 [Grafana 仪表盘门户](https://grafana.com/grafana/dashboards/13502)提供的官方 Grafana 仪表盘来可视化 OpenStor 指标。

仪表盘的 JSON 文件可参考[此处](/docs-assets/metrics/prometheus/grafana/openstor-overview.json)。

![Grafana](/docs-assets/metrics/prometheus/grafana/grafana-openstor.svg)

+++
title = "如何使用 Prometheus 监控 OpenStor 服务器"
description = "Prometheus 是一个云原生监控平台。"
+++

[Prometheus](https://prometheus.io) 是一个云原生监控平台。

Prometheus 提供多维数据模型，使用指标名称和键值对标识时间序列数据，并通过基于 HTTP/HTTPS 的拉取（pull）模型采集数据。

OpenStor 默认在 `/openstor/v2/metrics/cluster` 以需认证的端点形式导出兼容 Prometheus 的数据。希望监控 OpenStor 实例的用户可以将 Prometheus 配置指向该端点以抓取数据。本文档介绍如何安装 Prometheus 并配置其从 OpenStor 服务器抓取数据。

**目录**

- [前置条件](#prerequisites)
    - [1. 下载 Prometheus](#1-download-prometheus)
    - [2. 配置 Prometheus 指标的认证方式](#2-configure-authentication-type-for-prometheus-metrics)
    - [3. 配置 Prometheus](#3-configuring-prometheus)
        - [3.1 需认证的 Prometheus 配置](#3-1-authenticated-prometheus-config)
        - [3.2 公开访问的 Prometheus 配置](#3-2-public-prometheus-config)
    - [4. 更新 prometheus.yml 中的 `scrape_configs` 部分](#4-update-scrape-configs-section-in-prometheus-yml)
    - [5. 启动 Prometheus](#5-start-prometheus)
    - [6. 配置 Grafana](#6-configure-grafana)
- [OpenStor 暴露的指标列表](#list-of-metrics-exposed-by-openstor)

## 前置条件 {#prerequisites}

如需快速上手 OpenStor，请参阅 [OpenStor 快速入门文档](https://github.com/openstor/openstor#quick-start)。
按照以下步骤开始使用 Prometheus 监控 OpenStor。

### 1. 下载 Prometheus {#1-download-prometheus}

为你的平台[下载最新版](https://prometheus.io/download) Prometheus，然后将其解压：

```sh
tar xvfz prometheus-*.tar.gz
cd prometheus-*
```

Prometheus 服务器是一个名为 `prometheus`（在 Microsoft Windows 上为 `prometheus.exe`）的单一二进制文件。运行该二进制文件并传入 `--help` 标志以查看可用选项：

```sh
./prometheus --help
usage: prometheus [<flags>]

The Prometheus monitoring server

. . .
```

更多详情请参阅 [Prometheus 文档](https://prometheus.io/docs/introduction/first_steps/)。

### 2. 配置 Prometheus 指标的认证方式 {#2-configure-authentication-type-for-prometheus-metrics}

OpenStor 支持两种 Prometheus 认证模式：`jwt` 或 `public`，默认以 `jwt` 模式运行。若要允许无需认证公开访问 Prometheus 指标，请按如下方式设置环境变量：

```
export OPENSTOR_PROMETHEUS_AUTH_TYPE="public"
openstor server ~/test
```

### 3. 配置 Prometheus {#3-configuring-prometheus}

#### 3.1 需认证的 Prometheus 配置 {#3-1-authenticated-prometheus-config}

> 如果 OpenStor 已配置为无需认证暴露指标，则不需要使用 `openstor-cli` 生成 Prometheus 配置。你可以跳过本节，直接阅读 3.2 节。

OpenStor 中的 Prometheus 端点默认需要认证。Prometheus 支持使用 Bearer Token 对抓取请求进行认证，可使用 `openstor-cli` 生成的配置覆盖默认 Prometheus 配置。要为某个别名生成 Prometheus 配置，请按如下方式使用 [openstor-cli](https://github.com/openstor/openstor-cli#readme)：`openstor-cli admin prometheus generate <alias>`。

该命令将生成如下 `prometheus.yml` 中的 `scrape_configs` 部分：

```yaml
scrape_configs:
- job_name: openstor-job
  bearer_token: <secret>
  metrics_path: /openstor/v2/metrics/cluster
  scheme: http
  static_configs:
  - targets: ['localhost:9000']
```

#### 3.2 公开访问的 Prometheus 配置 {#3-2-public-prometheus-config}

如果 Prometheus 端点的认证方式设置为 `public`，以下 Prometheus 配置即可开始从 OpenStor 抓取指标数据。
每次采集只需从任意一台服务器抓取一次即可。

##### 集群
```yaml
scrape_configs:
- job_name: openstor-job
  metrics_path: /openstor/v2/metrics/cluster
  scheme: http
  static_configs:
  - targets: ['localhost:9000']
```

##### 节点（可选）
你也可以按需采集每个节点的指标，这需要针对每个服务器实例分别配置。
```yaml
scrape_configs:
- job_name: openstor-job
  metrics_path: /openstor/v2/metrics/node
  scheme: http
  static_configs:
  - targets: ['localhost:9000']
```

### 4. 更新 prometheus.yml 中的 `scrape_configs` 部分 {#4-update-scrape-configs-section-in-prometheus-yml}

要使每次抓取请求获得授权，请将生成的 `scrape_configs` 部分复制并粘贴到 `prometheus.yml` 中，然后重启 Prometheus 服务。

### 5. 启动 Prometheus {#5-start-prometheus}

通过运行以下命令启动（或重启）Prometheus 服务：

```sh
./prometheus --config.file=prometheus.yml
```

其中 `prometheus.yml` 是配置文件的名称。现在你可以在 Prometheus 仪表盘中查看 OpenStor 指标。默认情况下，Prometheus 仪表盘可通过 `http://localhost:9090` 访问。

### 6. 配置 Grafana {#6-configure-grafana}

配置好 Prometheus 后，你可以使用 Grafana 对 OpenStor 指标进行可视化展示。
请参阅[此文档以配置 Grafana 展示 OpenStor Prometheus 指标](/topics/zh-cn-prometheus-grafana/)。

## OpenStor 暴露的指标列表 {#list-of-metrics-exposed-by-openstor}

OpenStor 服务器在 `/openstor/v2/metrics/cluster` 端点上暴露以下指标，所有指标均可通过 Prometheus 仪表盘访问。你也可以直接从自己已配置的服务器获取暴露指标示例及其定义：

```sh
: "${OPENSTOR_ENDPOINT:?Set your OpenStor base URL}"
curl "${OPENSTOR_ENDPOINT%/}/openstor/v2/metrics/cluster"
```

### 报告的指标列表

[可在本文中查看报告的指标列表](/topics/zh-cn-prometheus-list/)

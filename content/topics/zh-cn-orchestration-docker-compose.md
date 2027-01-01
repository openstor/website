+++
title = "使用Docker Compose部署OpenStor"
description = "Docker Compose允许定义和运行单主机，多容器Docker应用程序。"
+++

Docker Compose允许定义和运行单主机，多容器Docker应用程序。

如需本地开发的带内嵌 [OpenStor Console](/topics/zh-cn-dashboard/) 的 OpenStor 服务端示例（包含 HTTPS S3/STS 与管理端点、生成的开发 CA 与 Console IAM 初始化），请使用 [Docker Compose 快速开始](/topics/zh-cn-quickstart/)。下方的分布式示例启动位于 Nginx 后的 OpenStor 服务端实例。

使用Compose，您可以使用Compose文件来配置OpenStor服务。 然后，使用单个命令，您可以通过你的配置创建并启动所有分布式OpenStor实例。 分布式OpenStor实例将部署在同一主机上的多个容器中。 这是建立基于分布式OpenStor的开发，测试和预发布环境的好方法。

## 1. 前提条件

* 熟悉 [Docker Compose](https://docs.docker.com/compose/overview/).
* Docker已经在本机安装，从[这里](https://www.docker.com/community-edition#/download)下载相关的安装器。

## 2. 在Docker Compose上运行分布式OpenStor

在Docker Compose上部署分布式OpenStor,请下载[docker-compose.yaml](/docs-assets/orchestration/docker-compose/docker-compose.yaml)和[nginx.conf](/docs-assets/orchestration/docker-compose/nginx.conf)到你的当前工作目录。Docker Compose会pull OpenStor Docker Image,所以你不需要手动去下载OpenStor binary。然后运行下面的命令

### GNU/Linux and macOS

```sh
docker-compose pull
docker-compose up
```

### Windows

```sh
docker-compose.exe pull
docker-compose.exe up
```

示例通过 Nginx 代理四个 OpenStor 实例，默认在宿主机所有接口发布 9000 端口（`"9000:9000"`，本机可通过 `http://127.0.0.1:9000` 访问）提供 S3 端点，并在所有服务端启用 `--console-address ":9001"`，因此内嵌 [OpenStor Console](/topics/zh-cn-dashboard/) 默认位于 `http://127.0.0.1:9001/openstor/console/`。仅 `openstor1` 将管理监听器发布到主机环回地址（`127.0.0.1:9001:9001`），为浏览器会话、OIDC 事务与 Admin API 提供唯一固定的管理端点，同时 S3 流量保持 Nginx 负载均衡拓扑；若希望 S3 也仅绑定本机环回接口，可将 Nginx 端口映射改为 `"127.0.0.1:9000:9000"`。默认的 `OPENSTOR_CONSOLE_PUBLIC_URL` 与 `OPENSTOR_CONSOLE_S3_PUBLIC_URL` 是与容器监听端口一致的字面环回源；如需在本地环回之外暴露 Console，请将两者覆盖为 HTTPS 源，并配置受信任代理或直连 TLS。使用 [OpenStor CLI](https://github.com/openstor/openstor-cli#readme)验证访问；当端口、TLS 或代理配置不同时，请配置实际的 S3/Admin URL 与独立 CA 设置。

### 注意事项

* 默认情况下Docker Compose file使用的是最新版的OpenStor server的Docker镜像，你可以修改image tag来拉取指定版本的[OpenStor Docker image](https://github.com/orgs/openstor/packages/container/package/openstor).

* 默认情况下会创建4个openstor实例，你可以添加更多的OpenStor服务（最多总共16个）到你的OpenStor Compose deployment。添加一个服务
  * 复制服务定义并适当地更改新服务的名称。
  * 更新每个服务中的命令部分。
  * 更新 Nginx 配置中的 upstream，加入新实例。

  关于分布式OpenStor的更多资料，请访问[这里](/topics/zh-cn-distributed/)。

* 当前 Compose 示例中的 OpenStor 服务在容器网络使用 9000，由 Nginx 映射到主机 9000。已有部署应保留自己的端口与代理配置。

### 了解更多
- [Docker Compose概述](https://docs.docker.com/compose/overview/)
- [OpenStor Docker快速入门](/topics/zh-cn-docker/)
- [使用Docker Swarm部署OpenStor](/topics/zh-cn-orchestration-docker-swarm/)
- [OpenStor纠删码快速入门](/topics/zh-cn-erasure/)

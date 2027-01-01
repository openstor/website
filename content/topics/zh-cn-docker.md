+++
title = "OpenStor Docker 快速入门"
description = "安装 Docker Engine 或启用 Linux 容器的 Docker Desktop。OpenStor 发布的容器镜像是 Linux 镜像，在 macOS 和 Windows 上也通过 Linux 容器运行。发布流程构建 Linux amd64 与 arm64 镜像。"
+++

## 带内嵌 Console 的服务端

如需通过一条命令启动带内嵌 HTTPS [OpenStor Console](/topics/zh-cn-dashboard/) 的单一 OpenStor 服务端容器与专用 Console IAM 用户，请使用 [Docker Compose 快速开始](/topics/zh-cn-quickstart/)。示例会生成本地开发 CA，并仅将 HTTPS S3/STS（`https://localhost:9444`）与原生管理监听器（`https://localhost:9445`）发布到 `127.0.0.1`。内嵌 Console 位于 `https://localhost:9445/openstor/console/`，不存在独立的 Dashboard 服务或镜像。下方的 `docker run` 示例启动同一服务端镜像并启用管理监听器。

## 环境与镜像

安装 [Docker Engine](https://docs.docker.com/engine/install/) 或启用 Linux 容器的 Docker Desktop。OpenStor 发布的容器镜像是 Linux 镜像，在 macOS 和 Windows 上也通过 Linux 容器运行。发布流程构建 Linux amd64 与 arm64 镜像。

OpenStor 镜像仅发布到 GitHub Container Registry（GHCR）：

```sh
docker pull ghcr.io/openstor/openstor:latest
```

下文使用 `ghcr.io/openstor/openstor:latest` 进行本地体验。实际部署请固定经过审核的版本标签或摘要，见[发布验证步骤](/topics/zh-cn-releasing/)。

## 启动带持久存储的本地服务

首次设置非默认凭据后，请安全保存。Unix 下生成密码的命令依赖 OpenSSL；重启或连接客户端时，应继续使用同一组凭据。

### Linux 与 macOS

```sh
export OPENSTOR_ROOT_USER=openstor-admin
OPENSTOR_ROOT_PASSWORD="$(openssl rand -hex 32)"
export OPENSTOR_ROOT_PASSWORD

docker volume create openstor-data
docker run -d --name openstor \
  -p 127.0.0.1:9000:9000 -p 127.0.0.1:9001:9001 \
  -e OPENSTOR_ROOT_USER -e OPENSTOR_ROOT_PASSWORD \
  -e OPENSTOR_CONSOLE_PUBLIC_URL=http://127.0.0.1:9001 \
  -e OPENSTOR_CONSOLE_S3_PUBLIC_URL=http://127.0.0.1:9000 \
  --mount source=openstor-data,target=/data \
  ghcr.io/openstor/openstor:latest server --console-address ":9001" /data
```

### Windows PowerShell 7.1 或更新版本

输入为本次部署保存的非默认凭据。命名卷可避免 Windows 与 Linux 主机路径的差异：

```powershell
$env:OPENSTOR_ROOT_USER = Read-Host 'Root username'
$env:OPENSTOR_ROOT_PASSWORD = Read-Host 'Root password' -MaskInput

docker volume create openstor-data
docker run -d --name openstor `
  -p 127.0.0.1:9000:9000 -p 127.0.0.1:9001:9001 `
  -e OPENSTOR_ROOT_USER -e OPENSTOR_ROOT_PASSWORD `
  -e OPENSTOR_CONSOLE_PUBLIC_URL=http://127.0.0.1:9001 `
  -e OPENSTOR_CONSOLE_S3_PUBLIC_URL=http://127.0.0.1:9000 `
  --mount source=openstor-data,target=/data `
  ghcr.io/openstor/openstor:latest server --console-address ":9001" /data
```

S3/STS 端点为 <http://127.0.0.1:9000>，原生管理监听器为 <http://127.0.0.1:9001>。使用已配置的凭据，通过 OpenStor CLI [验证上传与下载](https://github.com/openstor/openstor/blob/main/README_zh_CN.md#验证部署)，同一别名可保存两个端点。管理监听器通过 `--console-address`（以及可选的 `--console-certs-dir`）配置，提供 Admin API 与位于 `/openstor/console/` 的内嵌 Console。请将 `OPENSTOR_CONSOLE_PUBLIC_URL` 与 `OPENSTOR_CONSOLE_S3_PUBLIC_URL` 设为浏览器可达的源；仅当两个端点都是字面环回 URL 时才允许 HTTP。连接时保留 S3/Console 端口与代理映射。使用 `--ca`/`caFile` 与 `--admin-ca`/`adminCAFile` 分别配置 S3 与 Admin 的 CA 信任；选中的 CA 材料故障关闭，两个端点绝不隐式继承彼此的信任，详见 [CLI 端点 TLS 指南](/topics/zh-cn-cli-sdk/#cli-endpoint-ca)。

命名卷不会随容器删除。重新创建容器时，应使用同一数据卷与凭据。临时测试可去掉 `--mount` 和 `-d`，加上 `--rm`；Docker 会在删除该容器时清理匿名数据卷。若已有实例运行，请使用不同容器名和空闲端口。

## 凭据、密钥文件与非 root 运行

镜像入口脚本拒绝缺失、不完整、默认或冲突的凭据。必须配置 `OPENSTOR_ROOT_USER` 与 `OPENSTOR_ROOT_PASSWORD`，或对应 `_FILE` 变量；不读取旧凭据变量名。

使用密钥文件时，将 `OPENSTOR_ROOT_USER_FILE` 和／或 `OPENSTOR_ROOT_PASSWORD_FILE` 指向容器内可读、非空的普通文件。绝对路径会强制检查文件是否存在。同一凭据同时设置非空环境值和已存在的 `_FILE` 文件会报错。这些变量由容器入口脚本读取，裸金属二进制不读取它们。

非 root 本地部署请使用仓库中的[安全 Compose 配置](https://github.com/openstor/openstor/blob/main/README_DOCKER_SECURITY.md)与 [docker-compose.secure.yml](https://github.com/openstor/openstor/blob/main/docker-compose.secure.yml)，其中说明了固定 UID/GID 的权限、密码文件挂载与重启升级注意事项。若使用 `docker run --user` 配合主机目录挂载，请先确保所选数字 UID/GID 能写入该目录。Windows 容器的 Active Directory 凭据规格不适用于这些 Linux 镜像。

### Docker Swarm secrets

在已初始化的 Swarm 上，下面的 Unix shell 示例用已保存的凭据创建密钥并启动一个服务。示例不发布端口；请另行配置私有服务网络或适当的入口。

```sh
: "${OPENSTOR_ROOT_USER:?请先设置已保存的用户名}"
: "${OPENSTOR_ROOT_PASSWORD:?请先设置已保存的密码}"
printf '%s' "$OPENSTOR_ROOT_USER" | docker secret create openstor-root-user -
printf '%s' "$OPENSTOR_ROOT_PASSWORD" | docker secret create openstor-root-password -

docker service create --name openstor \
  --secret openstor-root-user --secret openstor-root-password \
  --env OPENSTOR_ROOT_USER_FILE=/run/secrets/openstor-root-user \
  --env OPENSTOR_ROOT_PASSWORD_FILE=/run/secrets/openstor-root-password \
  --env OPENSTOR_CONSOLE_PUBLIC_URL=http://127.0.0.1:9001 \
  --env OPENSTOR_CONSOLE_S3_PUBLIC_URL=http://127.0.0.1:9000 \
  --mount type=volume,source=openstor-data,target=/data \
  ghcr.io/openstor/openstor:latest server --console-address ":9001" /data
```

密钥生命周期见 [Docker Swarm secrets 指南](https://docs.docker.com/engine/swarm/secrets/)。这不是分布式存储部署。本地卷属于单个节点，重新调度服务前应处理好节点与存储位置的关系。存储拓扑见[分布式部署](/topics/zh-cn-distributed/)和[纠删码](/topics/zh-cn-erasure/)。

## 查看状态与重启

```sh
docker ps -a
docker logs openstor
docker stats openstor
docker stop openstor
docker start openstor
```

`docker start` 沿用已有容器的环境与挂载。修改终端中的凭据不会改变已有容器；需要以预期环境重新创建容器，并复用原数据卷。升级或删除数据卷前应先备份。

## 从当前工作目录构建镜像

根目录的 `Dockerfile` 编译传入的构建上下文，包括本地修改。在克隆的仓库中运行：

```sh
docker build --build-arg VCS_REF="$(git rev-parse HEAD)" -t localhost/openstor:local .
```

将启动示例中的镜像替换为 `localhost/openstor:local` 即可。`make docker` 则先构建主机二进制，再通过 `Dockerfile.dev` 复制到镜像，二进制必须匹配容器的 Linux 架构。发布流程使用 `Dockerfile.ci` 与预编译发行二进制；

## 继续阅读

- [容器凭据与安全 Compose 配置](https://github.com/openstor/openstor/blob/main/README_DOCKER_SECURITY.md)
- [分布式部署](/topics/zh-cn-distributed/)与[纠删码](/topics/zh-cn-erasure/)
- [TLS](/topics/zh-cn-tls/)，包括证书挂载
- [OpenStor CLI 配置与独立管理端点](https://github.com/openstor/openstor-cli/blob/main/docs/zh_CN/configuration.md)
- [历史编排示例](/topics/zh-cn-orchestration/)：使用前应按当前服务核对镜像、凭据和拓扑

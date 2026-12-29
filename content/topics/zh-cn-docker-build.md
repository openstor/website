+++
title = "使用 Docker 从检出的源码构建"
description = "docker build -t openstor-local . 会直接从当前目录编译服务器（包含本地修改）。独立的 OpenStor Dashboard 需从自己的仓库与镜像单独构建和运行。该构建不会克隆仓库或检出远程 main 分支。"
+++

`docker build -t openstor-local .` 会直接从当前目录编译服务器，并包含本地修改。
服务端镜像不内置 Web UI。独立的 [OpenStor Dashboard](/topics/zh-cn-dashboard/) 需从独立的
[openstor/dashboard](https://github.com/openstor/dashboard) 仓库与 `ghcr.io/openstor/dashboard` 镜像单独构建和运行。该构建不会克隆仓库或检出远程
`main` 分支，且 Git 元数据会被排除在构建上下文之外。

如需对干净且可标识提交的检出源码进行构建：

```sh
docker build --build-arg VCS_REF="$(git rev-parse HEAD)" -t openstor-local .
docker run --rm openstor-local --version
```

`VCS_REF` 仅是元数据，而非源码选择器。其默认值为 `unknown`，这也支持从下载的源码压缩包构建。
不要为包含未提交修改（dirty）的生产构建附加未经限定的提交标识。`VERSION` 可选用于提供 RFC3339 格式的构建时间；
`GO_VERSION` 用于选择构建器镜像。该开发用 Dockerfile 继续使用共享的 `buildscripts/gen-ldflags.go` 以及发布构建的 `kqueue` 和
`trimpath` 设置。公开发布版本仍沿用现有的精确提交二进制工作流与 `Dockerfile.ci`；此变更不会执行任何发布操作。

Docker 源码 CI 会注入一个未提交的版本标记，并检查构建出的容器能否正确报告该标记。元数据测试在没有 Git 检出的环境中运行，
并会拒绝格式错误的提交覆盖参数。下载依赖和基础镜像仍然需要网络访问；保证本地源码正确性并不等同于承诺逐比特可复现构建。

## CI 镜像中的运行时软件包刷新

`Dockerfile.ci` 会在写入版本标签和复制二进制文件之前安装运行时软件包，因此仅更改二进制文件不会在 QEMU 下重新运行系统包管理器。
构建参数 `RUNTIME_REFRESH` 控制该缓存层的过期时机：

- Edge 推送在同一 UTC 日内共享该镜像层。次日的首次构建会更新该层；手动触发 Docker (edge) 工作流则会立即强制刷新，
  包括同一天内发布安全修复的情况。
- 每次稳定版 Release 运行及重新运行都会独立更新运行时软件包。
- Edge 和 Release 使用各自的 GitHub Actions 缓存作用域，以避免相互覆盖构建快照。二者的目标架构列表和镜像校验保持一致。

在本地使用 `Dockerfile.ci` 构建时，可传入
`--build-arg RUNTIME_REFRESH="$(date -u +%Y-%m-%d)"` 以确保至少按日刷新，
或指定新值以及使用 `--no-cache` 强制立即刷新软件包。若未覆盖该参数，本地构建可能会复用 `local` 运行时层。
仅更改 `RELEASE` 参数时，会按设计保留缓存的运行时软件包。

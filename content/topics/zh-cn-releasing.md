+++
title = "发布 OpenStor"
description = "OpenStor 发布使用不可变 UTC 时间戳标签 RELEASE.YYYY-MM-DDTHH-MM-SSZ。发布流程构建带固定 SDK、kits 与 Console 资源来源证据的经验证稳定草稿，由人工发布未改变且通过验收的字节，并按需在验证记录摘要后执行稳定版推广。"
+++

OpenStor 发布使用不可变 UTC 时间戳标签 `RELEASE.YYYY-MM-DDTHH-MM-SSZ`。发布流程逐步构建经验证的稳定草稿，由人工发布未改变且通过验收的字节，并按需在验证记录摘要后执行稳定版推广。草稿、发布和推广共享 `openstor-stable-promotion` 并发锁，发布和推广必须人工触发。

## 内部库依赖与 Console 资源标识

`openstor-sdk` 与 `openstor-kits` 是内部库。它们没有独立的发布标签、构建产物、镜像或发布流程；其 `main` 分支 CI 是发布门禁。应用（`openstor` 与 `openstor-cli`）在各自 `go.mod` 中通过 Go 提交伪版本固定经过测试的库提交，保持 `github.com/openstor/openstor-sdk/v8` 模块路径，并在每个应用发布的证据与清单中记录经过测试的 SDK 与 kits 提交。不得为应用创建 SemVer 产品版本，也不得为库创建独立发布标签。

库依赖固定版本与 `go.sum` 条目在打标签前必须使用全新的空 `GOMODCACHE` 对照模块代理进行验证；不得根据本地热缓存、工作区检出或其他仓库推导或手动编辑校验和。

Console 是静态前端资源，不是第三个应用、运行时服务或容器镜像。它源自 RustFS Console `v0.1.52` 提交 `dea797f2e4e38a1295a9612aef96d7b9d3dacda7`，并构建为包含 `index.html`、`provenance.json`、`sbom.json`、`THIRD_PARTY_NOTICES.txt`、保留的许可/署名文件（`LICENSE`、`NOTICE`、`CREDITS`）以及 `licenses/` 下内置字体 OFL 文件的 `openstor-console-<tag>.zip`。OpenStor 构建使用固定的版本、URL 与 SHA-256 记录，不允许浮动 `latest` 资源。获取时校验 SHA-256、安全归档成员、预期文件与 `index.html`，失败即中止构建。每个平台构建使用相同的 Console 资源标识，`release-manifest.json`/证据记录 Console 源码提交、源码标签与资源 SHA-256。

1. 准备：更新 `RELEASE_NOTES.md`。`release-notes.py` 从选定的标签提交读取说明，并将相对 Markdown 链接绑定到该提交；不使用自动 PR/提交摘要，也不追加历史迁移公告。要求目标提交上的 `go.yml`、`lint.yml` 和发布检查（`release-checks.yml`）成功。打标签前使用全新的空 `GOMODCACHE` 验证固定的 OpenStor SDK 与 kits 提交及 `go.sum`，并验证固定的 Console 资源版本/URL/SHA-256 与内嵌资源冒烟测试。

GitHub 发布标题和发布说明中的版本引用使用准确的不可变标签 `RELEASE.YYYY-MM-DDTHH-MM-SSZ`；不要使用 SemVer 或 `v1.0.0` 这类产品版本号。发布时自动生成标签，不要向用户询问版本号。
2. 构建草稿：`prepare-release-tag.py` 创建标签并触发 `release.yml`。流程验证源码、发布说明与精确 main CI 提交；解析固定 Console 资源版本/URL/SHA-256，校验安全归档成员与 `index.html`，在每个平台构建中嵌入相同资源，并在发布证据中记录 Console 源码提交、标签与资源 SHA-256；构建四个平台（`linux/amd64`、`linux/arm64`、`darwin/arm64`、`windows/amd64`）二进制和校验和，进行带内嵌 Console 静态资源的 Linux amd64 冒烟测试，拒绝覆盖已有版本镜像，推送固定版本 Linux amd64/arm64 镜像并校验 GHCR 摘要；在 `release-manifest.json` 中记录源码提交、经过测试的 SDK 与 kits 提交、Console 源码提交/标签/资源 SHA-256 以及镜像摘要，包含适用的许可证、`NOTICE`、`CREDITS`、SBOM 与来源证明，上传草稿后重新下载并逐字节核对。
3. 应用发布：OpenStor 与 `openstor-cli` 保留各自的应用发布流程。Console 静态资源标识是由 OpenStor 记录的额外来源证据，不是第三个运行时应用、镜像、部署或发布门禁。不存在独立浏览器服务草稿、镜像或跨仓库三方验收/发布顺序。每个应用的草稿、手动发布与推广均对照自身记录的清单、源码提交、依赖固定版本与镜像摘要进行校验。GitHub 与镜像仓库发布并非原子事务，发布前应检查输出。
4. 发布已验证的草稿：在 `main` 分支以唯一输入 `tag` 运行 **Publish verified draft release**（`publish-release.yml`），它通过 `buildscripts/release-candidate.py --publish` 核验未变更草稿的下载校验和、绑定源码与依赖的证据、远端标签提交及 GHCR 摘要，并将发布转为公开（不设置 `latest`）。随后对已公开且清单已验证的稳定版本单独运行 Stable release promotion（稳定版推广）。仅允许最新时间戳稳定版更新 `latest`；先校验并更新镜像摘要别名，再更新 GitHub latest。
5. 核验：检查四个二进制、`openstor-<tag>-checksums.txt`、`release-manifest.json`、发布说明、源/镜像身份、记录的经过测试的 SDK/kits 提交，以及 Console 源码提交/标签/资源 SHA-256。确认发布产物包含适用的许可证、`NOTICE`、`CREDITS`、SBOM 与来源证明。清单不是签名。可用 `docker run --rm "ghcr.io/openstor/openstor:$TAG" --version` 检查版本；启动和 S3 检查需配置 `OPENSTOR_ROOT_USER` 与 `OPENSTOR_ROOT_PASSWORD`。详见[容器凭据](https://github.com/openstor/openstor/blob/main/README_DOCKER_SECURITY.md)。内嵌 Console 检查需启用 `--console-address`，确认 `GET /openstor/console/runtime-config.json` 返回 `Cache-Control: no-store` 且不含密钥，并确认内嵌 Console 在 `/openstor/console/` 下提供。

失败时重跑原工作流的失败任务以复用镜像输出；不得覆盖部分已发布的版本镜像。若已验证草稿未变化，可使用相同标签重试发布工作流（`publish-release.yml`）而无需重新构建；若草稿字节在发布前变化，须重新运行暂存校验与校验和/证据核对后再发布；绝不可放宽校验以迁就变更字节。历史无清单版本被拒绝，非时间戳标签不参与 latest 排序。

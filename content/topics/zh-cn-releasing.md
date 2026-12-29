+++
title = "发布 OpenStor"
description = "OpenStor 发布使用不可变 UTC 时间戳标签 RELEASE.YYYY-MM-DDTHH-MM-SSZ。发布流程逐步构建经验证的稳定草稿、由人工发布未改变且通过验收的字节，并按需分别执行稳定版推广。草稿、发布和推广共享 openstor-cli-stable-promotion 并发锁，发布和推广必须人工触发。"
+++

OpenStor 发布使用不可变 UTC 时间戳标签 `RELEASE.YYYY-MM-DDTHH-MM-SSZ`。发布流程逐步构建经验证的稳定草稿、由人工发布未改变且通过验收的字节，并按需分别执行稳定版推广。草稿、发布和推广共享 `openstor-cli-stable-promotion` 并发锁，发布和推广必须人工触发。

## 内部库依赖

`openstor-sdk` 与 `openstor-kits` 是内部库。它们没有独立的发布标签、构建产物、镜像或发布流程；其 `main` 分支 CI 是发布门禁。应用（`openstor`、`openstor-cli` 与 `dashboard`）在各自 `go.mod` 中通过 Go 提交伪版本固定经过测试的库提交，保持 `github.com/openstor/openstor-sdk/v8` 模块路径，并在每个应用发布的证据与清单中记录经过测试的 SDK 与 kits 提交。不得为应用创建 SemVer 产品版本，也不得为库创建独立发布标签。

库依赖固定版本与 `go.sum` 条目在打标签前必须使用全新的空 `GOMODCACHE` 对照模块代理进行验证；不得根据本地热缓存、工作区检出或其他仓库推导或手动编辑校验和。

1. 准备：更新 `RELEASE_NOTES.md`。`release-notes.py` 从选定的标签提交读取说明，并将相对 Markdown 链接绑定到该提交；不使用自动 PR/提交摘要，也不追加历史迁移公告。要求目标提交上的 `go.yml`、`codeql.yml` 和发布检查成功。打标签前使用全新的空 `GOMODCACHE` 验证固定的 OpenStor SDK 与 kits 提交及 `go.sum`。

GitHub 发布标题和发布说明中的版本引用使用准确的不可变标签 `RELEASE.YYYY-MM-DDTHH-MM-SSZ`；不要使用 SemVer 或 `v1.0.0` 这类产品版本号。发布时自动生成标签，不要向用户询问版本号。
2. 构建草稿：`prepare-release-tag.py` 创建标签并触发 `release.yml`。流程构建四个平台（`linux/amd64`、`linux/arm64`、`darwin/arm64`、`windows/amd64`）二进制和校验和，进行 Linux amd64 冒烟测试，拒绝覆盖已有版本镜像，推送固定版本 Linux amd64/arm64 镜像并校验 GHCR 摘要，在 `release-manifest.json` 中记录源码提交、经过测试的 SDK 与 kits 提交以及镜像摘要，上传草稿后重新下载并逐字节核对。
3. 三方草稿验收与按序发布：在三个仓库为同一时间戳标签准备稳定草稿与不可变版本镜像：`openstor/dashboard`（`dashboard`、`ghcr.io/openstor/dashboard`）、`openstor/openstor-cli`（`openstor-cli`、`ghcr.io/openstor/openstor-cli`）以及 `openstor/openstor`（`openstor`、`ghcr.io/openstor/openstor`）。三个草稿全部就绪后，运行 `openstor/dashboard` main 分支的 `triple-release-acceptance.yml`，审核草稿资产、打包程序字节、源码提交、六个平台镜像清单（每个仓库的 `linux/amd64` 与 `linux/arm64`）、三个二进制一致的 SDK 伪版本 pin、发布证据/清单中经过测试的 SDK 与 kits 提交、必需 profile、显式 OIDC/浏览器决定和验收 SHA-256。随后按固定顺序 `dashboard -> openstor-cli -> openstor` 在各仓库 main 分支手动运行 `publish-release.yml`，提供 `tag`、`acceptance_run_id` 与 `attestation_sha256`，并配置跨仓库读取令牌 `RELEASE_ACCEPTANCE_TOKEN`；`release-stage.py publish` 校验三个草稿均未变化、顺序中较早仓库已发布且较晚仓库仍为草稿，并核对打包程序哈希与镜像身份，不重新构建或替换资产，也不更新 latest。
4. 稳定版推广：对已验证的已发布稳定版本单独运行 Stable release promotion。仅允许最新时间戳稳定版更新 `latest`；先校验并更新镜像摘要别名，再更新 GitHub latest。
5. 核验：检查四个二进制、`openstor-<tag>-checksums.txt`、`release-manifest.json`、发布说明、源/镜像身份以及记录的经过测试的 SDK/kits 提交。清单不是签名。可用 `docker run --rm "ghcr.io/openstor/openstor:$TAG" --version` 检查版本；启动和 S3 检查需配置 `OPENSTOR_ROOT_USER` 与 `OPENSTOR_ROOT_PASSWORD`。详见[容器凭据](https://github.com/openstor/openstor/blob/main/README_DOCKER_SECURITY.md)和 [dashboard 发布流程](https://github.com/openstor/dashboard/blob/main/docs/releasing.md)。

失败时重跑原工作流的失败任务以复用镜像输出；不得覆盖部分已发布的版本镜像。已验收字节变化必须使用新标签并重新验收；不得修改验收摘要或放宽校验。历史无清单版本被拒绝，非时间戳标签不参与 latest 排序。

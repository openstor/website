+++
title = "Releasing OpenStor / 发布指南"
description = "OpenStor releases use immutable UTC timestamp tags: RELEASE.YYYY-MM-DDTHH-MM-SSZ. The release workflow builds a verified stable draft with pinned SDK, kits and Console asset provenance, manual publication publishes accepted unchanged bytes, and optional promotion updates aliases only after verifying recorded digests."
+++

OpenStor releases use immutable UTC timestamp tags: `RELEASE.YYYY-MM-DDTHH-MM-SSZ`. The release workflow builds a verified stable draft, manual publication publishes accepted unchanged bytes, and optional promotion updates aliases only after verifying recorded digests. Draft, publication, and promotion share the `openstor-stable-promotion` concurrency lock; publication and promotion require explicit manual dispatch.

## Internal library dependencies and Console asset identity

`openstor-sdk` and `openstor-kits` are internal libraries. They have no independent release tags, artifacts, images, or release workflow; CI on `main` is their release gate. The applications (`openstor` and `openstor-cli`) pin the tested library commits with Go commit pseudo-versions in `go.mod`, keep the `github.com/openstor/openstor-sdk/v8` module path, and record the tested SDK and kits commits in each application release's evidence and manifest. Do not create separate library release tags or SemVer product versions for applications.

Library dependency pins and `go.sum` entries must be verified from a fresh empty `GOMODCACHE` against the module proxy before tagging; do not derive or hand-edit checksums from a warm local cache, workspace checkout, or another repository.

The Console is a static frontend asset, not a third application, runtime service, or container image. It is forked from RustFS Console `v0.1.52` commit `dea797f2e4e38a1295a9612aef96d7b9d3dacda7` and built as `openstor-console-<tag>.zip` with `index.html`, `provenance.json`, `sbom.json`, `THIRD_PARTY_NOTICES.txt`, preserved license/attribution files (`LICENSE`, `NOTICE`, `CREDITS`), and bundled font OFL files under `licenses/`. OpenStor builds consume a pinned version, URL, and SHA-256 record; no floating `latest` asset is allowed. Fetching validates the SHA-256, safe archive members, expected files, and `index.html`, and failure stops the build. Every platform build uses the same Console asset identity, and `release-manifest.json`/evidence records the Console source commit, source tag, and asset SHA-256.

## 1. Prepare and verify

Review and update `RELEASE_NOTES.md` for each release. `buildscripts/release-notes.py` reads the notes directly from the selected tagged commit and rewrites relative Markdown links to `openstor/openstor/blob/<source SHA>/...`, preserving external links and code examples. Automatic PR/commit excerpts are disabled; `RELEASE_NOTES.md` is the release body.

GitHub release titles and release-note version references use the exact immutable tag `RELEASE.YYYY-MM-DDTHH-MM-SSZ`; do not use SemVer or product version labels such as `v1.0.0`. Generate the tag at release time instead of asking for a version number.

Require successful main `go.yml`, `lint.yml`, and release checks (`release-checks.yml`) on the exact source commit before tagging. Verify the pinned OpenStor SDK and kits commits and `go.sum` with a fresh empty `GOMODCACHE`, and verify the pinned Console asset version/URL/SHA-256 and embedded asset smoke test. A green pull request alone is not a release gate.

## 2. Build and stage a draft

`prepare-release-tag.py` creates the immutable tag and dispatches `release.yml`. The draft workflow:

1. Validates source, release notes, and the exact main CI commit; rejects published releases and prerelease drafts.
2. Resolves the pinned Console asset version/URL/SHA-256, verifies safe archive members and `index.html`, embeds that same asset in every platform build, and records the Console source commit, tag, and asset SHA-256 in release evidence.
3. Builds the four launch-target binaries (`linux/amd64`, `linux/arm64`, `darwin/arm64`, `windows/amd64`) and checksums, and smoke-tests the Linux amd64 binary with the embedded Console static asset.
4. Refuses existing versioned image tags, pushes fixed-version Linux amd64/arm64 images without changing `latest`, and verifies the GHCR digest with a real startup/S3 probe.
5. Records the source commit, tested SDK and kits commits, Console source commit/tag/asset SHA-256, and registry digests in `release-manifest.json`, includes applicable licenses, `NOTICE`, `CREDITS`, SBOM, and provenance, regenerates checksums to cover binaries and manifest, uploads the draft assets, downloads them again, and compares bytes. The result remains a draft until explicit publication.

## 3. Application releases

OpenStor and `openstor-cli` retain their own application release flows. The Console static asset identity is additional provenance recorded by OpenStor; it is not a third runtime application, image, deployment, or release gate. There is no separate browser-service draft, image, or cross-repository triple acceptance/publication sequence. Each application's draft, manual publication, and promotion are validated against its own recorded manifest, source commit, dependency pins, and image digests.

Publication across GitHub and registries is not atomic; inspect outputs before announcing.

## 4. Stable promotion

Before promotion, publish the verified draft by running **Publish verified draft release** (`publish-release.yml`) on `main` with `tag` as its only input. It runs `buildscripts/release-candidate.py` with `--publish` to verify the unchanged draft's downloaded checksums, SBOM/SLSA evidence bound to source/dependencies, remote tag commit, and GHCR digest, and marks the release published without setting `latest`. Only run Stable release promotion for an already published release.

Separately dispatch Stable release promotion for an already published stable release with a verified manifest when requested. It validates source, allowed repositories, recorded digests, and timestamp ordering; only the newest published stable timestamp release may move `latest`. It verifies and updates registry aliases first, then GitHub latest. A delayed older promotion skips when a newer stable release exists.

## 5. Verify artifacts

Check the four binaries, `openstor-<tag>-checksums.txt`, `release-manifest.json`, release body, and manifest tag/source/image identities, recorded tested SDK/kits commits, and Console source commit/tag/asset SHA-256. Verify release artifacts include applicable licenses, `NOTICE`, `CREDITS`, SBOM, and provenance. The manifest is an identity record, not a cryptographic signature. Verify downloaded checksums and container digests:

```sh
docker buildx imagetools inspect "ghcr.io/openstor/openstor:$TAG"
docker pull "ghcr.io/openstor/openstor:$TAG"
docker run --rm "ghcr.io/openstor/openstor:$TAG" --version
```

The image `--version` needs no credentials. For startup and S3 checks, configure `OPENSTOR_ROOT_USER` and `OPENSTOR_ROOT_PASSWORD`; see [container credentials](https://github.com/openstor/openstor/blob/main/README_DOCKER_SECURITY.md). For embedded Console checks, enable `--console-address` and verify `GET /openstor/console/runtime-config.json` returns `Cache-Control: no-store` without secrets and that the embedded Console serves under `/openstor/console/`.

## Retries and boundaries

Re-run failed jobs of the original release workflow to retain successful image outputs; do not rebuild over partially published version tags. If a verified draft is unchanged, publication (`publish-release.yml`) can be retried with the same tag without rebuilding. If draft bytes change before publication, re-run staging verification and checksum/evidence checks before publishing; never relax validation to match changed bytes. Published releases are immutable and are never edited to adopt new bytes. Historical releases without manifests are refused; non-timestamp tags are ignored for latest ordering.

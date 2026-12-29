+++
title = "Releasing OpenStor / 发布指南"
description = "OpenStor releases use immutable UTC timestamp tags: RELEASE.YYYY-MM-DDTHH-MM-SSZ. The release workflow builds a verified stable draft, manual publication publishes accepted..."
+++

OpenStor releases use immutable UTC timestamp tags: `RELEASE.YYYY-MM-DDTHH-MM-SSZ`. The release workflow builds a verified stable draft, manual publication publishes accepted unchanged bytes, and optional promotion updates aliases only after verifying recorded digests. Draft, publication, and promotion share the `openstor-cli-stable-promotion` concurrency lock; publication and promotion require explicit manual dispatch.

## Internal library dependencies

`openstor-sdk` and `openstor-kits` are internal libraries. They have no independent release tags, artifacts, images, or release workflow; CI on `main` is their release gate. The applications (`openstor`, `openstor-cli`, and `dashboard`) pin the tested library commits with Go commit pseudo-versions in `go.mod`, keep the `github.com/openstor/openstor-sdk/v8` module path, and record the tested SDK and kits commits in each application release's evidence and manifest. Do not create separate library release tags or SemVer product versions for applications.

Library dependency pins and `go.sum` entries must be verified from a fresh empty `GOMODCACHE` against the module proxy before tagging; do not derive or hand-edit checksums from a warm local cache, workspace checkout, or another repository.

## 1. Prepare and verify

Review and update `RELEASE_NOTES.md` for each release. `buildscripts/release-notes.py` reads the notes directly from the selected tagged commit and rewrites relative Markdown links to `openstor/openstor/blob/<source SHA>/...`, preserving external links and code examples. Automatic PR/commit excerpts are disabled; `RELEASE_NOTES.md` is the release body.

GitHub release titles and release-note version references use the exact immutable tag `RELEASE.YYYY-MM-DDTHH-MM-SSZ`; do not use SemVer or product version labels such as `v1.0.0`. Generate the tag at release time instead of asking for a version number.

Require successful main `go.yml`, `codeql.yml`, and release checks on the exact source commit before tagging. Verify the pinned OpenStor SDK and kits commits and `go.sum` with a fresh empty `GOMODCACHE`. A green pull request alone is not a release gate.

## 2. Build and stage a draft

`prepare-release-tag.py` creates the immutable tag and dispatches `release.yml`. The draft workflow:

1. Validates source, release notes, and the exact main CI commit; rejects published releases and prerelease drafts.
2. Builds the four launch-target binaries (`linux/amd64`, `linux/arm64`, `darwin/arm64`, `windows/amd64`) and checksums, and smoke-tests the Linux amd64 binary.
3. Refuses existing versioned image tags, pushes fixed-version Linux amd64/arm64 images without changing `latest`, and verifies the GHCR digest with a real startup/S3 probe.
4. Records the source commit, tested SDK and kits commits, and registry digests in `release-manifest.json`, regenerates checksums to cover binaries and manifest, uploads the draft assets, downloads them again, and compares bytes. The result remains a draft until explicit publication.

## 3. Triple draft acceptance and ordered publication

Prepare stable drafts and immutable version images for the same timestamp tag in all three repositories: `openstor/dashboard` (`dashboard`, `ghcr.io/openstor/dashboard`), `openstor/openstor-cli` (`openstor-cli`, `ghcr.io/openstor/openstor-cli`), and `openstor/openstor` (`openstor`, `ghcr.io/openstor/openstor`).

After all three drafts exist, run the official `openstor/dashboard` main workflow `triple-release-acceptance.yml` with the shared tag. Review its successful run, exact draft assets, packaged program bytes, source commits, all six platform image manifests (`linux/amd64` and `linux/arm64` for each repository), identical SDK pseudo-version pins across the three binaries, recorded tested SDK and kits commits in release evidence/manifests, required profiles, explicit OIDC/browser decision, and acceptance SHA-256. Local candidate reports do not unlock publication.

Then manually run `publish-release.yml` on `main` in the fixed order `dashboard -> openstor-cli -> openstor`, supplying `tag`, `acceptance_run_id`, and `attestation_sha256` and configuring the cross-repository `RELEASE_ACCEPTANCE_TOKEN`. `release-stage.py publish` verifies that all three drafts are unchanged, that earlier repositories in the order are already published and later ones are still drafts, and that packaged binary hashes and image identities match acceptance. It never rebuilds or replaces assets or updates GitHub latest. Publication across GitHub and registries is not atomic; inspect outputs before announcing.

## 4. Stable promotion

Separately dispatch Stable release promotion for an already published stable release with a verified manifest when requested. It validates source, allowed repositories, recorded digests, and timestamp ordering; only the newest published stable timestamp release may move `latest`. It verifies and updates registry aliases first, then GitHub latest. A delayed older promotion skips when a newer stable release exists.

## 5. Verify artifacts

Check the four binaries, `openstor-<tag>-checksums.txt`, `release-manifest.json`, release body, and manifest tag/source/image identities and recorded tested SDK/kits commits. The manifest is an identity record, not a signature or attestation. Verify downloaded checksums and container digests:

```sh
docker buildx imagetools inspect "ghcr.io/openstor/openstor:$TAG"
docker pull "ghcr.io/openstor/openstor:$TAG"
docker run --rm "ghcr.io/openstor/openstor:$TAG" --version
```

The image `--version` needs no credentials. For startup and S3 checks, configure `OPENSTOR_ROOT_USER` and `OPENSTOR_ROOT_PASSWORD`; see [container credentials](https://github.com/openstor/openstor/blob/main/README_DOCKER_SECURITY.md). Triple acceptance and publication details live in [dashboard release process](https://github.com/openstor/dashboard/blob/main/docs/releasing.md).

## Retries and boundaries

Re-run failed jobs of the original release workflow to retain successful image outputs; do not rebuild over partially published version tags. Changed accepted bytes require a new release tag and fresh acceptance. Never edit an attestation or relax validation to match changed bytes. Expired or failed acceptance requires a fresh official manual run. Historical releases without manifests are refused; non-timestamp tags are ignored for latest ordering.

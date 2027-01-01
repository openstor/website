+++
title = "Staged publication and stable promotion"
description = "The tag build, release.yml, accepts an existing timestamp tag and requires successful main CI for its exact commit. Draft preparation, verified publication and stable promotion are separate operations with pinned SDK, kits and Console asset provenance."
+++

The tag build, `release.yml`, accepts an existing timestamp tag and requires
successful main CI for its exact commit. Draft preparation, accepted publication
and stable promotion are separate operations:

1. Build and checksum versioned binaries.
2. Push only fixed-version images, never `latest`; reject existing version tags
   rather than silently rebuilding over them. Authentication/transport failures
   are not evidence that a tag is absent.
3. Pull/run the GHCR image by digest and execute the existing real S3 startup,
   create/put/get/delete probe. This runtime smoke test covers Linux amd64; other
   release architectures are cross-compiled, not claimed to have been booted.
4. Resolve the pinned Console static asset version/URL/SHA-256, validate the
   SHA-256, safe archive members, expected files, and `index.html`, and embed the
   same asset identity in every platform build. Record the Console source commit,
   source tag, and asset SHA-256 alongside the source commit, tested SDK and kits
   commits, and registry digests in `release-manifest.json`. Include applicable
   licenses, `NOTICE`, `CREDITS`, SBOM, and provenance. Upload assets to a stable
   draft and download/compare every asset. Stop at the draft. Fixed-version images
   may already be public; this is not an RC or a guarantee of private
   distribution.
5. OpenStor and `openstor-cli` retain their own application release flows. The
   Console static asset is build input and release provenance for OpenStor, not a
   separate runtime service, image, deployment, or third application release.
   There is no cross-repository draft publication gate; each application validates
   and publishes its own recorded manifest, source commit, dependency pins, and
   image digests.
6. Publish the verified draft by running **Publish verified draft release**
   (`publish-release.yml`) on `main` with the tag as its only input (`tag`). It
   executes `buildscripts/release-candidate.py` with `--publish` to verify the
   downloaded draft's exact asset inventory and SHA-256 checksums, SPDX SBOM and
   unsigned SLSA provenance binding to the tag, `source_sha`, tested SDK/kits
   commits and pinned Console digest, remote Git tag resolution to `source_sha`,
   and GHCR image digest, then marks the unchanged release published with
   `draft=false` and `latest=false`. Never promote a release that is still a draft.
7. Separately run `Stable release promotion`, under a repository-wide concurrency group.
   It reads all published-release API pages, ignores drafts/prereleases, compares
   valid timestamp tags, checks the current tag commit and each registry digest,
   and promotes the recorded digests only when no newer stable release exists.
   The GitHub latest marker is updated after the registry aliases verify.

## Internal library dependencies

`openstor-sdk` and `openstor-kits` are internal libraries without independent
release tags, artifacts, images, or release workflows; CI on `main` is their
release gate. Applications (`openstor` and `openstor-cli`) pin the tested commits
with Go commit pseudo-versions in `go.mod` and record the tested SDK and kits
commits in their release evidence and manifests. Dependency pins and `go.sum`
must be verified from a fresh empty `GOMODCACHE` against the module proxy.
Application releases keep immutable `RELEASE.YYYY-MM-DDTHH-MM-SSZ` timestamp tags
and never use SemVer product versions; the SDK module path remains
`github.com/openstor/openstor-sdk/v8`.

The Console frontend is derived from RustFS Console `v0.1.52` commit
`dea797f2e4e38a1295a9612aef96d7b9d3dacda7` and packaged as
`openstor-console-<tag>.zip` with license/provenance records. OpenStor build
inputs pin its version, URL, and SHA-256; no floating latest asset is allowed.
The release manifest and evidence record the Console source commit, tag, and
asset SHA-256, and every platform build uses the same asset. Console requires an
immutable source/static-asset tag for `openstor-console-<tag>.zip`, but has no
runtime image or deployment and no ordered third-application publication gate.

## Publication and promotion share one critical section

The draft workflow's **release job**, manual publication and the entire
`Stable release promotion` workflow use the literal concurrency group
`openstor-stable-promotion`. Promotion holds it before
reading the published-release list and keeps it through version-digest checks,
registry alias writes, and the GitHub latest update. A mere extra read immediately
before writing would still leave a check-to-use race; the shared lock prevents
these workflows from publishing a newer release during that interval.

If the newer release publishes first, a delayed old promotion sees it and skips.
If the older promotion acquires the lock first, its alias updates finish before
the newer release becomes published. Disabling promotion for that newer release
intentionally leaves aliases unchanged; it does not let a delayed old job write
aliases after the new publication. A failed newer promotion likewise cannot make
a later old job eligible. Builds and fixed-version image pushes remain parallel.

The draft and publication workflows never call promotion. Preserve the same
literal lock around draft mutation and public publication, and on the whole
manual promotion workflow. All three lock users set `cancel-in-progress: false`
and `queue: max`, so up to 100
pending jobs/workflow runs can queue without replacing each other. Timestamp
validation, not queue order, decides which version may become latest.

## Retry without rebuilding

After publication, use Actions -> **Stable release promotion** -> **Run workflow**
on `main`, supplying the already published tag. It consumes that release's
manifest and never builds, uploads assets, creates tags or changes version tags.
This also repairs an interrupted alias update by repeating the same digests.
Older delayed tasks skip promotion rather than rolling latest back.

Before publication, prefer **Re-run failed jobs** in the original run so successful
binary/image jobs and their outputs are retained. Partially uploaded draft assets
can be retried while the release remains a draft. Do not delete a published
release to bypass immutability checks. A registry push that failed partway, or a
failed image smoke test after pushing, requires investigation and normally a NEW
tag: the workflow deliberately does not guess whether pre-existing version images
are safe to overwrite. Expired build-job artifacts do not authorize rebuilding
over partially published version tags. If a verified draft is unchanged,
publication can be retried by re-running **Publish verified draft release**
(`publish-release.yml`) on `main` with the same tag; it re-downloads and re-verifies
the draft without rebuilding. If draft asset bytes are changed before publication,
re-run staging verification and confirm checksums and evidence match before
publishing; never relax validation to match changed bytes. Published releases are
never modified to adopt new bytes.

## Boundaries

GitHub and multiple registries do not provide a cross-service atomic transaction.
A transient failure can leave aliases temporarily inconsistent; retry promotion
for the newest verified release instead of rebuilding or rolling back. The
concurrency group serializes these workflows, not out-of-band administrator
writes. Drain workflows started with the old, publication-unlocked definition
before adopting this protocol. A full concurrency queue or a manually cancelled
job still requires an explicit retry; check the run status before proceeding.
Legacy releases without a manifest are refused, not silently adopted. Historical
non-timestamp tags are not included in the timestamp version-order comparison.
The manifest is an identity record, not a signature. Checksums, the SPDX SBOM and
the unsigned in-toto/SLSA provenance statement bind artifact digests to the
source commit and dependency pins; they are not a Cosign/Sigstore signature or a
guarantee for every cross-compiled platform. Review the [release guide](/topics/releasing/) for
access requirements and manual inputs. No registry or release mutations are
performed by the PR regression tests.

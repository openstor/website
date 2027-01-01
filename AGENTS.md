# OpenStor Website Engineering Guide

This repository hosts the user-facing documentation and public website for the OpenStor project family.

## Scope

- This repository is the canonical home for user-facing documentation of all OpenStor projects: the server, OpenStor Charts, OpenStor Migrator, OpenStor CLI and Console, and OpenStor SDK.
- Individual product repositories keep code-coupled documents: `README.md`, `AGENTS.md`, specifications, status reports, provenance, license notices, release records, security evidence, and other artifacts that change together with code.
- Update documentation in this repository in the same change as the corresponding behavior change. During development, product repositories are checked out alongside this repository.

## Language

- English is the canonical language for all pages. Chinese translations live under `content/topics/` with the `zh-cn-` slug prefix.

## Authoring rules

- Every page under `content/topics/` is a standalone Markdown file with TOML front matter (`title`, `description`).
- Do not start page bodies with a top-level `#` heading; the documentation template renders the front-matter title as the page heading.
- Add new pages to `_data/nav.yml` in the correct section and order.
- Internal links use site paths such as `/topics/distributed/`. External links use the canonical repository URL.
- Reference images and example files from `static/docs-assets/` (site URL `/docs-assets/...`).
- Keep documentation aligned with the implementation: fail-closed behavior, unsupported states, and safety restrictions must be documented as they exist.
- Docker image examples must use the explicit `ghcr.io/openstor/...` registry host. Never use hostless image names that resolve to Docker Hub, and do not document Docker Hub as an OpenStor registry.

## Build and verification

```sh
zola build
python3 build/check_links.py
python3 build/test_docs_examples.py
```

If a check was not run, report it as "not verified", never as "passed".

## Licensing and provenance

- OpenStor-authored documentation is Apache-2.0 unless noted otherwise.
- Content derived from `openstor/migrator` retains its GNU AGPL-3.0 provenance.
- Site templates, styles, and static assets are adapted from the valkey.io website under the BSD 3-Clause License. Preserve `LICENSE-valkey-website` and `NOTICE`.


## Mandatory pre-commit and deployment checklist

Run and record this checklist before every `git commit` and `git push`. Unexecuted checks are `not verified`, never "passed". These rules come from real website CI, broken-link, rendering, and factual-drift failures.

### Failures and traps already observed (never repeat them)

1. **Python examples tests need PyYAML in CI venv, and system Python can mask missing CI dependency installs.** `build/test_docs_examples.py` imports `yaml` at module top level. `deploy.yml` installs `pyyaml==6.0.3` into `$RUNNER_TEMP/docs-test-venv` and appends its `bin` to `$GITHUB_PATH` before running `python3 build/test_docs_examples.py`. Local system Python already having `yaml` installed can hide a broken CI venv dependency step; conversely, running tests with `-B` matters locally because importing `yaml`/local modules generates `__pycache__/*.pyc`.
2. **`zola build` writes `public/` in the repository.** Running `zola build` directly inside the repo creates an ignored `public/` directory that must not be committed or left behind to confuse later `cp`/`grep` checks (e.g. grepping HTML both in source and `public/` double-counts strings and misleads verification). Build and link-check in a scratch copy outside the repository.
3. **Markdown edits broke table rendering by omitting a blank line.** Inserting text or a paragraph immediately above a Markdown `| ... |` header without an intervening blank line prevents Zola/pulldown-cmark from parsing it as a table. Verify built HTML `<table>` output in scratch build, not only Markdown source strings.
4. **Doc renames left new static files untracked or old URLs 404.** Renaming a download directory (e.g. `static/docs-assets/.../dashboard` -> `.../console`) without staging the new untracked files or updating every page/link reference caused `FileNotFoundError` or broken live links. Stage both additions and deletions and run `check_links.py` on the built site.
5. **Factual drift in release, flags, environment variable, and feature claims (found in audits).** Past drift included referencing removed `codeql.yml` on `openstor` (server uses `lint.yml`), wrong `publish`/`promote` release order, nonexistent `--admin-*` console flags, `OPENSTOR_COMPRESS` instead of `OPENSTOR_COMPRESS_ENABLE`, claiming Console manages event hold/replication/ILM or bucket CORS, claiming bootstrap 3600 fallback applies to invalid origins (only `sessionDurationSeconds` falls back to 3600), and describing conditional move 501 behavior as falling back to unconditional delete (it keeps the source and reports partial failure). Code/workflows are authoritative — verify every documented flag, env var, route, status code, and workflow name against the source before committing.

### Mandatory pre-commit commands

Run from the repository root before committing and before pushing:

```sh
# 1. Python documentation tests (no bytecode left in repo)
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s build -p 'test_*.py'
PYTHONDONTWRITEBYTECODE=1 python3 -B build/test_docs_examples.py

# 2. Full Zola build, link check, and HTML rendering sanity check in an isolated scratch copy outside the repo
SCRATCH="$(mktemp -d)"
cp -a . "$SCRATCH/site"
(
  cd "$SCRATCH/site"
  zola build
  python3 -B build/check_links.py
)
rm -rf "$SCRATCH"
```

Inspect scratch-built HTML for pages you edited (for example confirming expected `<table` tags and new text/links exist and old strings are gone) before deleting `$SCRATCH`. Use default existing `TMPDIR` (or `mkdir -p` a custom one first). If `pyyaml` is missing locally, install `pyyaml==6.0.3` in a temporary venv (`python3 -m venv "$SCRATCH/venv"`) just like `deploy.yml` rather than modifying global packages.

Clean any untracked `.pyc` only via `git ls-files --others` (never delete or `git checkout` tracked files). Verify `git status --porcelain` before committing shows all new files staged (`git add -A` reviewed by path) and is empty after commit — never leave `public/`, `.pyc`, or scratch files in the repo.

### Factual parity rules (EN, ZH, code, workflows)

- **Pair EN and ZH pages in the same commit.** Every user-visible change updates both the English page under `content/topics/` and its Chinese counterpart (`zh-cn-*.md` naming convention in `content/topics/`), keeping commands, flags, env vars, HTTP status codes, error codes, URLs, release tags, and limits consistent in substance. All code/YAML blocks that `test_docs_examples.py` parses must remain valid shell/YAML with expected structure (compose keys, Helm `--set` pairs, chart values, etc.).
- **Verify every name against source of truth, not memory**:
  - Release chain on `openstor` and `openstor-cli`: `prepare-release.yml` -> draft `release.yml` -> `publish-release.yml` (input `tag` only) -> `promote-release.yml` (input `tag`). Never skip `publish-release.yml` or imply `release.yml` publishes directly. Workflow names for server CI are `go.yml`, `lint.yml`, `release-checks.yml` (server has no `codeql.yml`; `openstor-cli` does have `codeql.yml`).
  - Console release and server pin: Console publishes `openstor-console-<tag>.zip` via `console` `release.yml` (title `== tag`, non-floating `RELEASE.*` tag); server pins tag, URL, SHA-256, and commit in `openstor/buildscripts/console-asset.json` plus extracted `internal/console/web/static` and `asset_identity.go`.
  - Server flags/env: management `--console-address` and `--console-certs-dir` (no single-port Admin fallback; S3 listener serves S3/STS/RPC/health/metrics only), compression env `OPENSTOR_COMPRESS_ENABLE` (verify exact names in `openstor` code before writing).
  - Console product scope: embedded static Console serves IAM/OIDC, standard S3 Object Lock (retention/legal hold), bucket policy/tagging/quota/versioning/lifecycle/encryption, object operations, sharing, etc.; per-bucket CORS is not implemented by the server (compat GET returns `NoSuchCORSConfiguration`, no PUT/DELETE) so docs must not claim a Console CORS editor; OpenStor event hold, replication, and ILM are managed via `openstor-cli`, Admin APIs, and S3 APIs rather than Console pages. Management CORS allows only the exact Console origin.
  - Bootstrap, BCL, users, and conditional transfer contracts must match spec and server tests: `runtime-config.json` non-2xx/invalid origin fails closed without caching failed promise and `sessionDurationSeconds` missing/malformed/outside `[900,43200]` falls back to `3600`; BCL returns `200` only on full commit (`duplicate:true` on replay), `400` validation, `405` (`Allow: POST`), `429` (`Retry-After: 1`), `503` (`partial:true`, `Retry-After: 1`, no replay commit); user creation conflict on `createOnly` is `409 UserAlreadyExists` while default `AddUser` upsert is unchanged; non-atomic conditional copy/move/rename uses best-effort `ListObjectsV2` (`HeadObject` for leading-slash keys) pre-check requiring destination `s3:ListBucket` (`403` is an error, never treated as absence), and `501` on conditional source delete keeps source and returns partial failure (`copied:true`) without unconditional delete fallback.
  - Chart docs: SemVer chart tags `vX.Y.Z`, `version`/`appVersion` pre-updated before tag, OCI `oci://ghcr.io/openstor/charts/openstor:<X.Y.Z>` and image `ghcr.io/openstor/openstor:<RELEASE...>` with explicit `ghcr.io` host.
- **CI workflow parity**: `deploy.yml` runs `zola build` -> `check_links.py` -> venv install `pyyaml==6.0.3` + `PATH` prepend -> `python3 build/test_docs_examples.py` -> Pagefind -> artifact upload -> deploy. If new Python tests/scripts import third-party packages, install them pinned in the `Install documentation test dependencies` step before test steps (with `$GITHUB_PATH` venv activation preserved) and keep step ordering so no tests or link checks run after deploy. Keep `deploy.yml` YAML valid and do not alter Pages permissions/URLs unintentionally.

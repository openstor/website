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

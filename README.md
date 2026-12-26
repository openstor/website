# OpenStor Website

Source for the [openstor.dev](https://openstor.dev) documentation website. The site is built with [Zola](https://www.getzola.org/) 0.23. Its dark homepage and documentation layout are styled after the [documentdb.github.io](https://github.com/documentdb/documentdb.github.io) site, while remaining on Zola templates and Markdown content here. Search is provided by [Pagefind](https://pagefind.app/).

This repository is also the canonical home for user-facing OpenStor documentation across projects:

- server guides migrated from `openstor/openstor` (`content/topics/`)
- Kubernetes and Helm chart guides (`content/topics/charts.md`, `content/topics/kubernetes.md`)
- migration guide for `openstor/migrator` (`content/topics/migrator.md`)
- CLI and SDK pointers (`content/topics/cli-sdk.md`)

Code-coupled documents (AGENTS files, specifications, release records, security evidence, provenance, status, and repository READMEs) remain in their own repositories. When developing across projects, check them out side by side; update user-facing documentation in this repository in the same change as the code.

## Build locally

1. Install [Zola](https://www.getzola.org/documentation/getting-started/installation/) 0.23.
2. Run:

```sh
zola build
# or for live preview:
zola serve
```

Open <http://127.0.0.1:1111/>.

Search is built in CI after `zola build` with Pagefind's extended binary, which is required for Chinese (and Japanese/Thai) word segmentation. To try it locally, download `pagefind_extended` from the Pagefind releases and run `zola build && pagefind_extended --site public --serve`.

## Content layout

- `content/_index.md` (English) and `content/zh-cn/_index.md` (Simplified Chinese) with `templates/index.html` — home pages.
- `content/topics/` — documentation topics (English and `zh-cn-` prefixed Chinese pages).
- `_data/nav.yml` — languages (docs index and home paths), documentation menu sections, localized section titles, and English/Chinese topic slug pairs.
- `static/docs-assets/` — images and example files referenced by topics.
- `templates/` and `sass/` — site layout and dark theme adapted from the documentdb.github.io visual style; base documentation utilities and fonts retain valkey.io provenance.
- `static/assets/js/language.js` — header language dropdown, browser-language default, and saved preference.
- `static/assets/js/docs-sections.js` and `copy-code.js` — H2 section cards and code-block copy buttons on documentation pages.
- `build/` — documentation checks run in CI.

## Language switching

Pages default to English, and supported languages (currently English and Simplified Chinese) are declared in `_data/nav.yml` along with their BCP-47 match patterns and localized prompt strings. The header has an English / 中文 dropdown on the right, and documentation links between translated pages carry `hreflang` alternates. When a reader's browser language (`navigator.languages`) matches a supported language that differs from the current page language, `language.js` displays a dismissible top suggestion banner written in that matched language without forcing a redirect. Selecting a language saves the preference in `localStorage`, and dismissing the banner remembers the choice so it does not reappear.

All documentation topics are maintained as English and Simplified Chinese pairs in `_data/nav.yml`.

## Checks

```sh
zola build
python3 build/check_links.py
python3 build/test_docs_examples.py
```

## Deployment

Every push to `main` builds the site and deploys it to GitHub Pages with the custom domain `openstor.dev`. Release and other project repositories keep their own READMEs; user guides live here.

## License and provenance

See [LICENSE](LICENSE), [LICENSE-valkey-website](LICENSE-valkey-website), and [NOTICE](NOTICE).

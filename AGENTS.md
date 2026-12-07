# Repository guide

## Book sources

- `modules/en/toc.yml` is the canonical English TOC; each `modules/<language>/toc.yml`
  selects that language's pages or explicit `../en/` fallbacks. TOC file paths
  are relative to the language directory.
- Filenames begin with a shared page ID (`0`, a module number, or `EX` plus a
  number). Each language must start with page `0`, may omit English pages, and
  cannot introduce IDs absent from English. Filenames and titles can differ.
- Keep Markdown independently editable: assets are referenced relative to the
  source via `../../assets/`. Preserve heading numbering frontmatter and
  translate `short_title` when translating numbered lessons.
- `assets/site/` contains the theme styles and scripts; `assets/modules/` and
  `assets/shared/` contain lesson assets.

## Build and deployment

- `.github/scripts/build_multilingual.py` copies sources to temporary per-language
  builds, normalizes TOC paths for MyST, builds each language, and assembles
  `_build/html`. It does not overlay translated content. It also removes
  year-only dates from temporary build copies, not from source.
- `LANGUAGES` in the builder maps directory names to display names, URL prefixes,
  and HTML language codes. Add a mapping before adding an unsupported language.
  Brazilian Portuguese uses `pr/` as its source directory and `pt-br/` in URLs.
- The builder derives page routes from MyST output and generates language
  selector data, legacy redirects, and the injected site scripts. Unlisted
  translations are unavailable on that page; explicit English fallbacks use
  `lang="en"`. Keep redirect targets, base paths, and route mappings consistent.
- `sidebar.js` keeps the left TOC groups open; `outline.js` copies rendered
  heading numbers into the right-hand outline after hydration and navigation.
  `myst.yml` alone builds an English-only automatic TOC, not the multilingual
  site or its injected scripts.
- `.github/workflows/deploy-book.yml` supplies the Pages base path and public
  URL. `generate_site_map.py` combines native MyST sitemaps and replaces the
  prerender host with that public URL; it also writes `robots.txt`. A subpath
  site's `robots.txt` does not replace the origin-root file for discovery.
  Run the sitemap step once after a fresh multilingual build.
- Treat `_build/` as generated output; edit the sources instead.

## Checks

Run focused checks for the area changed:

```bash
python -m unittest discover -s tests
node --test tests/test_language_switcher.js tests/test_sidebar.js tests/test_outline.js
python .github/scripts/check_image_paths.py
python .github/scripts/build_multilingual.py --strict
```

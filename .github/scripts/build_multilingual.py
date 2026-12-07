#!/usr/bin/env python3
"""Build a Jupyter Book 2 site for each available Markdown translation."""

import argparse
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
LANGUAGES = {
    "en": ("English", "", "en"),
    "fr": ("Français", "fr", "fr"),
    "es": ("Español", "es", "es"),
    "pr": ("Português (Brasil)", "pt-br", "pt-BR"),
}


def available_languages(source):
    directory = source / "languages"
    if not directory.exists():
        return ["en"]
    available = []
    for path in sorted(directory.iterdir()):
        if not path.is_dir() or not list(path.rglob("*.md")):
            continue
        if path.name not in LANGUAGES or path.name == "en":
            raise ValueError(f"Unsupported translation directory: {path}")
        available.append(path.name)
    return ["en", *available]


def translation_files(source, language):
    directory = source / "languages" / language
    for translation in sorted(directory.rglob("*.md")):
        relative = translation.relative_to(directory)
        if not (source / relative).is_file() or relative.parts[0] in {"languages", "_build"}:
            raise ValueError(f"Translation has no matching English Markdown file: {translation}")
        yield translation, relative


def omit_year_only_dates(book):
    for path in book.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            continue
        end = text.find("\n---", 4)
        if end < 0:
            continue
        frontmatter = text[4:end]
        updated, count = re.subn(
            r"(?m)^date:[ \t]*(['\"]?)\d{4}\1[ \t]*$", "", frontmatter
        )
        if count:
            path.write_text(text[:4] + updated + text[end:], encoding="utf-8")
            print(f"Omitting year-only date from rendered page: {path.relative_to(book)}",
                  flush=True)


def site_path(base, prefix, slug=""):
    parts = [part.strip("/") for part in (base, prefix, slug) if part.strip("/")]
    return "/" + "/".join(quote(part, safe="/") for part in parts) + ("/" if parts else "")


def page_routes(build_dir):
    pages = {}
    site = build_dir / "_build/site"
    xrefs = json.loads((site / "myst.xref.json").read_text(encoding="utf-8"))
    urls = {
        Path(entry["data"]).stem: entry["url"].strip("/")
        for entry in xrefs["references"] if entry.get("kind") == "page"
    }
    for path in (site / "content").rglob("*.json"):
        page = json.loads(path.read_text(encoding="utf-8"))
        if page.get("kind") != "Article":
            continue
        source = page["location"].lstrip("/")
        slug = page["slug"]
        if slug not in urls:
            raise ValueError(f"No route found for {source}")
        pages[source] = urls[slug]
    if not pages:
        raise ValueError(f"No book pages were produced in {build_dir}")
    return pages


def add_legacy_redirects(site, routes, base, prefix):
    for source, slug in routes.items():
        old_path = Path(source).with_suffix(".html")
        redirect = site / prefix / old_path
        if redirect.exists():
            raise ValueError(f"Legacy redirect conflicts with an existing page: {redirect}")
        target = site_path(base, prefix, slug)
        safe_target = html.escape(target, quote=True)
        redirect.parent.mkdir(parents=True, exist_ok=True)
        redirect.write_text(
            '<!doctype html><html><head><meta charset="utf-8">'
            '<meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0;url={safe_target}">'
            f'<script>location.replace({json.dumps(target)} + location.search + location.hash);</script>'
            f'</head><body><a href="{safe_target}">Continue to this page</a></body></html>',
            encoding="utf-8",
        )


def decorate_pages(site, routes_by_language, active, base, source_dir):
    assets = site / "_ym"
    assets.mkdir()
    shutil.copy2(ROOT / "_static/language-switcher.js", assets)
    shutil.copy2(ROOT / "_static/google-analytics.js", assets)
    shutil.copy2(ROOT / "_static/cookie-consent.css", assets)
    shutil.copy2(ROOT / "_static/language-switcher.css", assets)
    language_info = [
        {"code": LANGUAGES[lang][2], "label": LANGUAGES[lang][0]}
        for lang in active
    ]
    routes = {}
    content_languages = {}
    for source in routes_by_language["en"]:
        links = {
            LANGUAGES[lang][2]: site_path(base, LANGUAGES[lang][1], routes_by_language[lang][source])
            for lang in active
        }
        for lang in active:
            page_path = links[LANGUAGES[lang][2]]
            routes[page_path] = links
            translated = lang != "en" and (source_dir / "languages" / lang / source).is_file()
            content_languages[page_path] = LANGUAGES[lang][2] if translated else "en"
    config = {"languages": language_info, "routes": routes, "contentLanguages": content_languages}
    (assets / "language-config.js").write_text(
        "window.youthMappersLanguages = " + json.dumps(config, ensure_ascii=True) + ";\n",
        encoding="utf-8",
    )
    asset_root = site_path(base, "_ym")
    extras = (
        f'<link rel="stylesheet" href="{asset_root}cookie-consent.css">'
        f'<link rel="stylesheet" href="{asset_root}language-switcher.css">'
        f'<script defer src="{asset_root}language-config.js"></script>'
        f'<script defer src="{asset_root}language-switcher.js"></script>'
        f'<script defer src="{asset_root}google-analytics.js"></script>'
    )
    for lang in active:
        prefix = LANGUAGES[lang][1]
        for slug in routes_by_language[lang].values():
            page = site / prefix / slug / "index.html"
            content = page.read_text(encoding="utf-8")
            content_language = content_languages[site_path(base, prefix, slug)]
            content = content.replace('<html lang="en"', f'<html lang="{content_language}"', 1)
            if "</head>" not in content:
                raise ValueError(f"Missing HTML head in {page}")
            page.write_text(content.replace("</head>", extras + "</head>", 1), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--strict", action="store_true", help="Fail on Jupyter Book build errors")
    parser.add_argument("--base-url", default="", help="Site base path, e.g. /YouthMappersAcademy")
    args = parser.parse_args()
    source = args.source.resolve()
    base = args.base_url.rstrip("/")
    if base and (not base.startswith("/") or "//" in base or "?" in base or "#" in base):
        parser.error("--base-url must be an absolute URL path")
    active = available_languages(source)
    output = source / "_build/html"
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="youthmappers-book-") as temp:
        temp = Path(temp)
        site = temp / "site"
        site.mkdir()
        routes = {}
        templates = None
        for lang in active:
            book = temp / f"source-{lang}"
            shutil.copytree(
                source, book,
                ignore=shutil.ignore_patterns(".git", ".venv", "_build", "languages", "__pycache__"),
            )
            if lang != "en":
                for translation, relative in translation_files(source, lang):
                    shutil.copy2(translation, book / relative)
            omit_year_only_dates(book)
            if templates is not None:
                shutil.copytree(templates, book / "_build/templates")
            prefix = LANGUAGES[lang][1]
            env = os.environ.copy()
            env["BASE_URL"] = site_path(base, prefix).rstrip("/")
            command = [sys.executable, "-m", "jupyter", "book", "build", "--html", "--ci"]
            if args.strict:
                command.append("--strict")
            subprocess.run(command, cwd=book, env=env, check=True)
            templates = book / "_build/templates"
            routes[lang] = page_routes(book)
            if lang != "en" and routes[lang].keys() != routes["en"].keys():
                raise ValueError(f"Page set differs between English and {lang}")
            built = book / "_build/html"
            shutil.copytree(built, site / prefix, dirs_exist_ok=True)
        decorate_pages(site, routes, active, base, source)
        for lang in active:
            add_legacy_redirects(site, routes[lang], base, LANGUAGES[lang][1])
        verification = source / "googlee63085d15fc885b1.html"
        if verification.exists():
            shutil.copy2(verification, site)
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(site, output)
    print(f"Built languages: {', '.join(active)}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

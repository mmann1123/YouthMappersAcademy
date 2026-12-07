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

import yaml

ROOT = Path(__file__).resolve().parents[2]
LANGUAGES = {
    "en": ("English", "", "en"),
    "fr": ("Français", "fr", "fr"),
    "es": ("Español", "es", "es"),
    "pr": ("Português (Brasil)", "pt-br", "pt-BR"),
}


def available_languages(source):
    directory = source / "modules"
    if not (directory / "en" / "toc.yml").is_file():
        raise ValueError("Missing modules/en/toc.yml")
    available = []
    for path in sorted(directory.iterdir()):
        if not path.is_dir() or path.name == "en":
            continue
        if path.name not in LANGUAGES:
            raise ValueError(f"Unsupported translation directory: {path}")
        if not (path / "toc.yml").is_file():
            raise ValueError(f"Missing TOC for {path}")
        available.append(path.name)
    return ["en", *available]


def page_id(path):
    match = re.match(r"^(EX\d+|\d+)(?=[-_. ])", Path(path).name, re.IGNORECASE)
    if not match:
        raise ValueError(f"Page filename needs a numeric or EX-prefixed ID: {path}")
    return match.group(1).upper()


def load_toc(source, language):
    path = source / "modules" / language / "toc.yml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("project"), dict):
        raise ValueError(f"Invalid TOC configuration: {path}")
    project = data["project"]
    if not isinstance(project.get("title"), str) or not project["title"].strip():
        raise ValueError(f"Missing project title in {path}")
    pages = {}

    def collect(entries):
        if not isinstance(entries, list):
            raise ValueError(f"TOC entries must be a list in {path}")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"Invalid TOC entry in {path}")
            if "file" not in entry and not isinstance(entry.get("title"), str):
                raise ValueError(f"TOC entry needs a file or title in {path}")
            if "file" in entry:
                filename = entry["file"]
                if not isinstance(filename, str):
                    raise ValueError(f"Invalid TOC file in {path}: {filename}")
                ref = (path.parent / filename).resolve()
                try:
                    relative = ref.relative_to(source.resolve())
                except ValueError:
                    raise ValueError(f"Invalid TOC file in {path}: {filename}") from None
                if (len(relative.parts) != 3 or relative.parts[0] != "modules"
                        or relative.parts[1] not in {"en", language} or relative.suffix != ".md"):
                    raise ValueError(f"Invalid TOC file in {path}: {filename}")
                if not ref.is_file():
                    raise ValueError(f"TOC file does not exist: {filename}")
                identifier = page_id(filename)
                if identifier in pages:
                    raise ValueError(f"Duplicate page ID {identifier} in {path}")
                pages[identifier] = relative.as_posix()
                entry["file"] = relative.as_posix()
            children = entry.get("children")
            if children is None:
                entry.pop("children", None)
            else:
                collect(children)
        entries[:] = [entry for entry in entries if "file" in entry or entry.get("children")]

    collect(project.get("toc"))
    if not pages or next(iter(pages)) != "0":
        raise ValueError(f"The first page in {path} must have ID 0")
    return project, pages


def configure_book(book, project, pages):
    config_path = book / "myst.yml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config.pop("extends", None)
    config["project"]["title"] = project["title"]
    config["project"]["toc"] = project["toc"]
    selected = set(pages.values())
    excluded = [path.relative_to(book).as_posix() for path in (book / "modules").rglob("*.md")
                if path.relative_to(book).as_posix() not in selected]
    config["project"].setdefault("exclude", []).extend(excluded)
    config_path.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")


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


def page_routes(build_dir, selected_pages):
    pages = {}
    site = build_dir / "_build/site"
    xrefs = json.loads((site / "myst.xref.json").read_text(encoding="utf-8"))
    urls = {
        Path(entry["data"]).stem: entry["url"].strip("/")
        for entry in xrefs["references"] if entry.get("kind") == "page"
    }
    identifiers = {value: key for key, value in selected_pages.items()}
    unrecognized = []
    for path in (site / "content").rglob("*.json"):
        page = json.loads(path.read_text(encoding="utf-8"))
        if page.get("kind") not in {"Article", "Notebook"}:
            continue
        source = page["location"].lstrip("/")
        slug = page["slug"]
        if source not in identifiers:
            unrecognized.append(source)
            continue
        if slug not in urls:
            raise ValueError(f"No route found for {source}")
        pages[identifiers[source]] = urls[slug]
    if pages.keys() != selected_pages.keys():
        raise ValueError(f"Missing book pages in {build_dir}: {selected_pages.keys() - pages.keys()}; "
                         f"unrecognized locations: {unrecognized}")
    return pages


def add_legacy_redirects(site, routes, english_routes, english_pages, base, prefix):
    def redirect_to(old_path, slug):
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

    for identifier, slug in routes.items():
        old_path = Path(english_pages[identifier]).name
        old_path = "intro.md" if identifier == "0" else old_path
        redirect_to(Path(old_path).with_suffix(".html"), slug)
        old_slug = english_routes[identifier]
        if prefix and old_slug and old_slug != slug:
            redirect_to(Path(old_slug) / "index.html", slug)


def decorate_pages(site, routes_by_language, pages_by_language, active, base):
    assets = site / "_ym"
    assets.mkdir()
    shutil.copy2(ROOT / "assets/site/language-switcher.js", assets)
    shutil.copy2(ROOT / "assets/site/sidebar.js", assets)
    shutil.copy2(ROOT / "assets/site/outline.js", assets)
    shutil.copy2(ROOT / "assets/site/google-analytics.js", assets)
    shutil.copy2(ROOT / "assets/site/cookie-consent.css", assets)
    shutil.copy2(ROOT / "assets/site/language-switcher.css", assets)
    language_info = [
        {"code": LANGUAGES[lang][2], "label": LANGUAGES[lang][0]}
        for lang in active
    ]
    routes = {}
    content_languages = {}
    for identifier in routes_by_language["en"]:
        links = {
            LANGUAGES[lang][2]: site_path(base, LANGUAGES[lang][1], routes_by_language[lang][identifier])
            for lang in active if identifier in routes_by_language[lang]
        }
        for lang in active:
            if identifier not in routes_by_language[lang]:
                continue
            page_path = links[LANGUAGES[lang][2]]
            routes[page_path] = links
            translated = lang != "en" and Path(pages_by_language[lang][identifier]).parts[1] == lang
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
        f'<script defer src="{asset_root}sidebar.js"></script>'
        f'<script defer src="{asset_root}outline.js"></script>'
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
    projects = {}
    pages = {}
    for lang in active:
        projects[lang], pages[lang] = load_toc(source, lang)
        if lang != "en" and pages[lang].keys() - pages["en"].keys():
            raise ValueError(f"Unknown page IDs in modules/{lang}/toc.yml: "
                             f"{pages[lang].keys() - pages['en'].keys()}")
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
                ignore=shutil.ignore_patterns(".git", ".venv", "_build", "__pycache__"),
            )
            configure_book(book, projects[lang], pages[lang])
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
            routes[lang] = page_routes(book, pages[lang])
            built = book / "_build/html"
            shutil.copytree(built, site / prefix, dirs_exist_ok=True)
        decorate_pages(site, routes, pages, active, base)
        for lang in active:
            add_legacy_redirects(site, routes[lang], routes["en"], pages["en"], base, LANGUAGES[lang][1])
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

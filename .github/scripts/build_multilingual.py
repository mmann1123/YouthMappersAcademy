#!/usr/bin/env python3
"""Build the book with Sphinx gettext catalogs for available languages."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[2]
LANGUAGES = {
    "en": ("English", ""),
    "fr": ("Français", "fr/"),
    "es": ("Español", "es/"),
    "pt_BR": ("Português (Brasil)", "pt-br/"),
}


def available_languages(source):
    locale_dir = source / "locale"
    if not locale_dir.exists():
        return ["en"]
    available = []
    for path in sorted(locale_dir.iterdir()):
        if not path.is_dir() or not list((path / "LC_MESSAGES").rglob("*.po")):
            continue
        if path.name not in LANGUAGES or path.name == "en":
            raise ValueError(f"Unsupported language catalog: {path}")
        available.append(path.name)
    return ["en", *available]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--strict", action="store_true", help="Treat book warnings as errors")
    args = parser.parse_args()
    source = args.source.resolve()
    active = available_languages(source)
    languages = [
        {"code": code.replace("_", "-").lower(), "label": LANGUAGES[code][0],
         "prefix": LANGUAGES[code][1]}
        for code in active
    ]
    output = source / "_build" / "html"
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="youthmappers-book-") as temp:
        temp = Path(temp)
        site = temp / "site"
        site.mkdir()
        for locale in active:
            config = yaml.safe_load((source / "_config.yml").read_text(encoding="utf-8"))
            sphinx = config.setdefault("sphinx", {}).setdefault("config", {})
            sphinx["language"] = locale
            context = sphinx.setdefault("html_context", {})
            context["i18n_languages"] = languages
            context["i18n_current"] = locale.replace("_", "-").lower()
            config_path = temp / f"{locale}.yml"
            config_path.write_text(
                yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8"
            )
            build_dir = temp / locale
            command = [sys.executable, "-c",
                       "from jupyter_book.cli.main import main; main()",
                       "build", str(source), "--config", str(config_path),
                       "--path-output", str(build_dir)]
            if args.strict:
                command.extend(["-W", "--keep-going"])
            subprocess.run(command, check=True)
            built = build_dir / "_build" / "html"
            if locale == "en":
                shutil.copytree(built, site, dirs_exist_ok=True)
            else:
                shutil.copytree(built, site / LANGUAGES[locale][1])
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(site, output)
    print(f"Built languages: {', '.join(active)}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

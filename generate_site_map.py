"""Generate a sitemap for canonical Jupyter Book 2 page URLs."""

import argparse
from datetime import date
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--site-url", default="https://mmann1123.github.io/YouthMappersAcademy/",
        help="Public URL of the book, including its base path",
    )
    args = parser.parse_args()
    site_url = args.site_url.rstrip("/") + "/"
    html_dir = Path("_build/html")
    if not html_dir.is_dir():
        parser.error(f"Book output does not exist: {html_dir}")

    urls = []
    for path in sorted(html_dir.rglob("index.html")):
        relative = path.parent.relative_to(html_dir)
        if any(part.startswith("_") for part in relative.parts):
            continue
        url = site_url + quote(relative.as_posix(), safe="/") if relative.parts else site_url
        if relative.parts:
            url += "/"
        urls.append(url)

    with (html_dir / "sitemap2.xml").open("w", encoding="utf-8") as output:
        output.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        output.write('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for url in urls:
            output.write(
                f"  <url><loc>{escape(url)}</loc><lastmod>{date.today().isoformat()}</lastmod>"
                "<changefreq>monthly</changefreq><priority>0.5</priority></url>\n"
            )
        output.write("</urlset>\n")


if __name__ == "__main__":
    main()

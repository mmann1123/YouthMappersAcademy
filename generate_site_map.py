"""Combine MyST's generated sitemaps using the public deployment URL."""

import argparse
from pathlib import Path
import sys
from urllib.parse import quote, unquote, urlsplit, urlunsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / ".github/scripts"))
from build_multilingual import LANGUAGES, available_languages

NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("", NS)


def generate_sitemap(html_dir, site_url, prefixes):
    base = urlsplit(site_url)
    if (base.scheme not in {"http", "https"} or not base.netloc or base.username
            or base.password or base.query or base.fragment):
        raise ValueError("--site-url must be an absolute HTTP(S) URL without query or fragment")
    base_path = base.path.rstrip("/")
    paths = []
    seen = set()
    sitemap_files = []
    for prefix in prefixes:
        sitemap = html_dir / prefix / "sitemap.xml"
        sitemap_files.append(sitemap)
        root = ET.parse(sitemap).getroot()
        if root.tag != f"{{{NS}}}urlset":
            raise ValueError(f"Invalid sitemap root: {sitemap}")
        entries = root.findall(f"{{{NS}}}url")
        if not entries:
            raise ValueError(f"Empty sitemap: {sitemap}")
        for entry in entries:
            loc = entry.findtext(f"{{{NS}}}loc")
            if not loc:
                raise ValueError(f"Missing URL in {sitemap}")
            parsed = urlsplit(loc)
            if (parsed.scheme != "http" or parsed.netloc != "pre.render"
                    or parsed.query or parsed.fragment):
                raise ValueError(f"Unexpected generated URL in {sitemap}: {loc}")
            route = parsed.path.strip("/")
            if any(unquote(part) in {".", ".."} or "/" in unquote(part)
                   for part in route.split("/")):
                raise ValueError(f"Invalid generated URL in {sitemap}: {loc}")
            path = "/".join(part for part in (base_path, prefix, route) if part)
            path = quote("/" + path.lstrip("/"), safe="/%:@!$&'()*+,;=-._~")
            if not route:
                path = path.rstrip("/") + "/"
            public_url = urlunsplit((base.scheme, base.netloc, path, "", ""))
            if public_url in seen:
                raise ValueError(f"Duplicate sitemap URL: {public_url}")
            seen.add(public_url)
            paths.append(public_url)

    output = ET.Element(f"{{{NS}}}urlset")
    for url in paths:
        entry = ET.SubElement(output, f"{{{NS}}}url")
        ET.SubElement(entry, f"{{{NS}}}loc").text = url
    ET.indent(output, space="  ")
    ET.ElementTree(output).write(html_dir / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    sitemap_url = urlunsplit((base.scheme, base.netloc, base_path + "/sitemap.xml", "", ""))
    (html_dir / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {sitemap_url}\n", encoding="utf-8"
    )
    for sitemap in sitemap_files:
        if sitemap.parent != html_dir:
            sitemap.unlink()
            robots = sitemap.parent / "robots.txt"
            if robots.exists():
                robots.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-url", required=True, help="Public URL including its base path")
    args = parser.parse_args()
    languages = available_languages(ROOT)
    try:
        generate_sitemap(ROOT / "_build/html", args.site_url,
                         [LANGUAGES[lang][1] for lang in languages])
    except (ValueError, OSError, ET.ParseError) as error:
        parser.exit(1, f"Cannot generate sitemap: {error}\n")


if __name__ == "__main__":
    main()

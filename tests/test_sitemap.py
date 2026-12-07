import tempfile
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

import generate_site_map as sitemap


class SitemapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "es").mkdir()

    def write_sitemap(self, prefix, urls):
        root = ET.Element(f"{{{sitemap.NS}}}urlset")
        for url in urls:
            item = ET.SubElement(root, f"{{{sitemap.NS}}}url")
            ET.SubElement(item, f"{{{sitemap.NS}}}loc").text = url
        ET.ElementTree(root).write(self.root / prefix / "sitemap.xml")

    def test_combines_native_pages_without_redirects_or_fabricated_dates(self):
        self.write_sitemap("", ["http://pre.render", "http://pre.render/caf%C3%A9"])
        self.write_sitemap("es", ["http://pre.render", "http://pre.render/lecci%C3%B3n"])
        (self.root / "es/robots.txt").write_text("Sitemap: http://pre.render/sitemap.xml")
        (self.root / "old-page").mkdir()
        (self.root / "old-page/index.html").write_text("legacy redirect")
        sitemap.generate_sitemap(self.root, "https://example.org/academy/", ["", "es"])
        tree = ET.parse(self.root / "sitemap.xml")
        self.assertEqual(
            [element.text for element in tree.findall(f".//{{{sitemap.NS}}}loc")],
            ["https://example.org/academy/", "https://example.org/academy/caf%C3%A9",
             "https://example.org/academy/es/", "https://example.org/academy/es/lecci%C3%B3n"],
        )
        self.assertFalse(tree.findall(f".//{{{sitemap.NS}}}lastmod"))
        self.assertIn("Sitemap: https://example.org/academy/sitemap.xml",
                      (self.root / "robots.txt").read_text())
        self.assertFalse((self.root / "es/sitemap.xml").exists())
        self.assertFalse((self.root / "es/robots.txt").exists())

    def test_root_site_and_unicode_route(self):
        self.write_sitemap("", ["http://pre.render", "http://pre.render/niño"])
        sitemap.generate_sitemap(self.root, "https://example.org", [""])
        urls = [e.text for e in ET.parse(self.root / "sitemap.xml").findall(
            f".//{{{sitemap.NS}}}loc")]
        self.assertEqual(urls, ["https://example.org/", "https://example.org/ni%C3%B1o"])

    def test_rejects_malformed_and_unexpected_input_before_writing(self):
        for bad_url in ("https://wrong.example/page", "http://pre.render/../page",
                        "http://pre.render/%2e%2e/page", "http://pre.render/page?query=1"):
            with self.subTest(bad_url=bad_url):
                self.write_sitemap("", ["http://pre.render"])
                self.write_sitemap("es", [bad_url])
                with self.assertRaises(ValueError):
                    sitemap.generate_sitemap(self.root, "https://example.org/academy", ["", "es"])
                self.assertIn("pre.render", (self.root / "sitemap.xml").read_text())
        self.write_sitemap("", ["http://pre.render"])
        for bad_base in ("example.org", "https://example.org/?q=1"):
            with self.subTest(bad_base=bad_base):
                with self.assertRaises(ValueError):
                    sitemap.generate_sitemap(self.root, bad_base, [""])


if __name__ == "__main__":
    unittest.main()

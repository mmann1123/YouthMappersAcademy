import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".github/scripts/build_multilingual.py"
spec = importlib.util.spec_from_file_location("build_multilingual", SCRIPT)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

image_spec = importlib.util.spec_from_file_location(
    "check_image_paths", ROOT / ".github/scripts/check_image_paths.py"
)
images = importlib.util.module_from_spec(image_spec)
image_spec.loader.exec_module(images)


class MultilingualBookTests(unittest.TestCase):
    def test_sitemap_preserves_language_paths_and_escapes_urls(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "_build/html/fr/lesson & map").mkdir(parents=True)
            (root / "_build/html/fr/lesson & map/index.html").write_text("", encoding="utf-8")
            (root / "_build/html/fr/old.html").write_text("redirect", encoding="utf-8")
            (root / "_build/html/_assets").mkdir()
            (root / "_build/html/_assets/index.html").write_text("", encoding="utf-8")
            subprocess.run([sys.executable, str(ROOT / "generate_site_map.py")],
                           cwd=root, check=True)
            tree = ElementTree.parse(root / "_build/html/sitemap2.xml")
            locations = [node.text for node in tree.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
            self.assertEqual(
                locations,
                ["https://mmann1123.github.io/YouthMappersAcademy/fr/lesson%20%26%20map/"],
            )

    def test_rejects_unknown_translation_language(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "languages" / "unknown"
            directory.mkdir(parents=True)
            (directory / "intro.md").write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unsupported"):
                build.available_languages(root)

    def test_rejects_translation_without_english_page(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "languages" / "es"
            directory.mkdir(parents=True)
            (directory / "missing.md").write_text("# Missing\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "no matching English"):
                list(build.translation_files(root, "es"))

    def test_translated_image_uses_english_page_location(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "chapters").mkdir()
            (root / "chapters/map.png").write_bytes(b"image")
            directory = root / "languages/es/chapters"
            directory.mkdir(parents=True)
            page = directory / "lesson.md"
            page.write_text("![Map](map.png)\n![Missing](missing.png)\n", encoding="utf-8")
            self.assertEqual(
                images.check_file(page, root / "chapters"),
                [("missing.png", "file not found")],
            )

    def test_markdown_translations_and_navigation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "myst.yml").write_text(
                "version: 1\nproject:\n  title: Test book\n  toc:\n"
                "    - file: intro.md\n    - file: 'chapters/lesson file.md'\n"
                "site:\n  template: book-theme\n  options:\n    folders: true\n",
                encoding="utf-8",
            )
            (root / "chapters").mkdir()
            (root / "static").mkdir()
            (root / "static/map.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"></svg>', encoding="utf-8"
            )
            (root / "intro.md").write_text(
                "# English introduction\n\nA **strong** [link](https://example.org).\n",
                encoding="utf-8",
            )
            (root / "chapters/lesson file.md").write_text(
                '---\ndate: "2024"\n---\n# English lesson\n', encoding="utf-8"
            )
            locale = root / "languages/fr"
            locale.mkdir(parents=True)
            (locale / "intro.md").write_text(
                "# Introduction française\n\nUn **lien** [utile](https://example.org).\n\n"
                "![Carte](static/map.svg)\n",
                encoding="utf-8")
            portuguese = root / "languages/pr"
            (portuguese / "chapters").mkdir(parents=True)
            (portuguese / "chapters/lesson file.md").write_text(
                "# Lição portuguesa\n", encoding="utf-8")
            command = [sys.executable, str(SCRIPT), "--source", str(root), "--strict",
                       "--base-url", "/book"]
            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True)
            self.assertEqual(result.returncode, 0, result.stdout)

            site = root / "_build/html"
            english = (site / "index.html").read_text(encoding="utf-8")
            french = (site / "fr/index.html").read_text(encoding="utf-8")
            config_text = (site / "_ym/language-config.js").read_text(encoding="utf-8")
            config = json.loads(config_text.removeprefix("window.youthMappersLanguages = ").removesuffix(";\n"))
            root_links = config["routes"]["/book/"]
            self.assertEqual(root_links["fr"], "/book/fr/")
            self.assertEqual(root_links["pt-BR"], "/book/pt-br/")
            lesson_links = next(links for path, links in config["routes"].items()
                                if path.startswith("/book/fr/") and path != "/book/fr/")
            fallback = (site / lesson_links["fr"].removeprefix("/book/") / "index.html").read_text(encoding="utf-8")
            portuguese_page = (site / lesson_links["pt-BR"].removeprefix("/book/") / "index.html").read_text(encoding="utf-8")
            self.assertIn("English introduction", english)
            self.assertIn('src="/book/_ym/language-switcher.js"', english)
            self.assertIn("Introduction française", french)
            self.assertIn('lang="fr"', french)
            self.assertIn("map-", french)
            self.assertIn("English lesson", fallback)
            self.assertNotIn("January 1, 2024", fallback)
            self.assertIn('lang="en"', fallback)
            self.assertEqual(config["contentLanguages"][lesson_links["fr"]], "en")
            self.assertIn("Lição portuguesa", portuguese_page)
            redirect = (site / "chapters/lesson file.html").read_text(encoding="utf-8")
            self.assertIn(lesson_links["en"], redirect)
            self.assertIn("location.search + location.hash", redirect)
            self.assertIn("English introduction", (root / "intro.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

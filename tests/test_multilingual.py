import importlib.util
from pathlib import Path
import shutil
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


class MultilingualBookTests(unittest.TestCase):
    def test_sitemap_preserves_language_paths_and_escapes_urls(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "_build/html/fr").mkdir(parents=True)
            (root / "_build/html/fr/lesson & map.html").write_text("", encoding="utf-8")
            subprocess.run([sys.executable, str(ROOT / "generate_site_map.py")],
                           cwd=root, check=True)
            tree = ElementTree.parse(root / "_build/html/sitemap2.xml")
            locations = [node.text for node in tree.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
            self.assertEqual(
                locations,
                ["https://mmann1123.github.io/YouthMappersAcademy/fr/lesson%20%26%20map.html"],
            )

    def test_rejects_unknown_catalog_language(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            locale = root / "locale" / "pr" / "LC_MESSAGES"
            locale.mkdir(parents=True)
            (locale / "intro.po").write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unsupported"):
                build.available_languages(root)

    def test_native_gettext_build_and_navigation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "_config.yml").write_text(
                "title: Test book\nexecute:\n  execute_notebooks: 'off'\n"
                "sphinx:\n  config:\n    language: en\n    locale_dirs: ['locale/']\n"
                "    gettext_compact: false\n    templates_path: ['_templates']\n"
                "    html_sidebars:\n      '**':\n"
                "        - language-switcher.html\n        - sbt-sidebar-nav.html\n",
                encoding="utf-8",
            )
            (root / "_toc.yml").write_text(
                "format: jb-book\nroot: intro\nchapters:\n- file: 'chapters/lesson file'\n",
                encoding="utf-8",
            )
            (root / "_templates").mkdir()
            shutil.copy2(ROOT / "_templates/language-switcher.html", root / "_templates")
            (root / "chapters").mkdir()
            (root / "intro.md").write_text(
                "# English introduction\n\nA **strong** [link](https://example.org).\n",
                encoding="utf-8",
            )
            (root / "chapters/lesson file.md").write_text("# English lesson\n", encoding="utf-8")
            locale = root / "locale/fr/LC_MESSAGES"
            locale.mkdir(parents=True)
            (locale / "intro.po").write_text(
                'msgid ""\nmsgstr ""\n'
                '"Content-Type: text/plain; charset=UTF-8\\n"\n'
                '"Language: fr\\n"\n\n'
                'msgid "English introduction"\nmsgstr "Introduction française"\n\n'
                'msgid "A **strong** [link](https://example.org)."\n'
                'msgstr "Un **lien** [utile](https://example.org)."\n',
                encoding="utf-8",
            )
            command = [sys.executable, str(SCRIPT), "--source", str(root), "--strict"]
            subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

            site = root / "_build/html"
            english = (site / "intro.html").read_text(encoding="utf-8")
            french = (site / "fr/intro.html").read_text(encoding="utf-8")
            fallback = (site / "fr/chapters/lesson file.html").read_text(encoding="utf-8")
            self.assertIn("English introduction", english)
            self.assertIn('href="./fr/intro.html"', english)
            self.assertIn("Introduction française", french)
            self.assertIn('<strong>lien</strong>', french)
            self.assertIn('href="https://example.org"', french)
            self.assertIn('href="./../intro.html"', french)
            self.assertIn("English lesson", fallback)
            self.assertIn('href="../../chapters/lesson%20file.html"', fallback)


if __name__ == "__main__":
    unittest.main()

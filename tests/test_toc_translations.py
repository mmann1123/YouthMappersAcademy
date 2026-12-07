import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "build_multilingual", ROOT / ".github/scripts/build_multilingual.py"
)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class LanguageTocTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for language in ("en", "es"):
            (self.root / "modules" / language).mkdir(parents=True)
        for path in ("modules/en/0-Intro.md", "modules/en/1-Lesson.md",
                     "modules/en/EX1-Exercise.md", "modules/es/1-Leccion.md"):
            (self.root / path).write_text("# Page\n", encoding="utf-8")
        self.toc = {
            "version": 1,
            "project": {
                "title": "Academia",
                "toc": [
                    {"file": "../en/0-Intro.md"},
                    {"title": "Lecciones", "children": [
                        {"file": "1-Leccion.md"},
                        {"file": "../en/EX1-Exercise.md"},
                    ]},
                ],
            },
        }
        self.toc_path = self.root / "modules/es/toc.yml"
        self.write_toc()

    def write_toc(self):
        self.toc_path.write_text(yaml.safe_dump(self.toc), encoding="utf-8")

    def test_translated_filenames_and_english_fallback(self):
        project, pages = builder.load_toc(self.root, "es")
        self.assertEqual(project["title"], "Academia")
        self.assertEqual(pages, {
            "0": "modules/en/0-Intro.md",
            "1": "modules/es/1-Leccion.md",
            "EX1": "modules/en/EX1-Exercise.md",
        })

    def test_duplicate_missing_and_invalid_ids_fail(self):
        children = self.toc["project"]["toc"][1]["children"]
        for ref in ("../en/1-Lesson.md", "2-Missing.md",
                    "../../1-Leccion.md", "../en/not-numbered.md"):
            with self.subTest(ref=ref):
                children[1]["file"] = ref
                self.write_toc()
                with self.assertRaises(ValueError):
                    builder.load_toc(self.root, "es")

    def test_empty_groups_are_omitted_from_partial_toc(self):
        self.toc["project"]["toc"].extend([
            {"title": "Advanced", "children": None},
            {"title": "Exercises", "children": []},
        ])
        self.write_toc()
        project, pages = builder.load_toc(self.root, "es")
        self.assertEqual(len(project["toc"]), 2)
        self.assertEqual(set(pages), {"0", "1", "EX1"})

    def test_config_uses_direct_source_paths_and_excludes_other_pages(self):
        project, pages = builder.load_toc(self.root, "es")
        (self.root / "myst.yml").write_text(
            "version: 1\nextends: [modules/en/toc.yml]\nproject:\n  exclude: []\n",
            encoding="utf-8",
        )
        builder.configure_book(self.root, project, pages)
        config = yaml.safe_load((self.root / "myst.yml").read_text(encoding="utf-8"))
        self.assertNotIn("extends", config)
        self.assertEqual(config["project"]["toc"], project["toc"])
        self.assertEqual(config["project"]["exclude"], ["modules/en/1-Lesson.md"])
        self.assertTrue((self.root / "modules/es/1-Leccion.md").exists())

    def test_legacy_and_previous_locale_routes_redirect(self):
        site = self.root / "site"
        site.mkdir()
        builder.add_legacy_redirects(
            site,
            {"0": "", "1": "leccion"},
            {"0": "", "1": "lesson"},
            {"0": "modules/en/0-Intro.md", "1": "modules/en/1-Lesson.md"},
            "/academy", "es",
        )
        self.assertIn("/academy/es/leccion/", (site / "es/lesson/index.html").read_text())
        self.assertIn("/academy/es/leccion/", (site / "es/1-Lesson.html").read_text())
        self.assertIn("/academy/es/", (site / "es/intro.html").read_text())

    def test_partial_languages_only_link_to_available_pages(self):
        site = self.root / "site"
        for path in ("index.html", "lesson/index.html", "es/index.html"):
            output = site / path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('<html lang="en"><head></head></html>', encoding="utf-8")
        builder.decorate_pages(
            site, {"en": {"0": "", "1": "lesson"}, "es": {"0": ""}},
            {"en": {"0": "modules/en/0-Intro.md", "1": "modules/en/1-Lesson.md"},
             "es": {"0": "modules/es/0-Intro.md"}}, ["en", "es"], "",
        )
        text = (site / "_ym/language-config.js").read_text(encoding="utf-8")
        data = json.loads(text.removeprefix("window.youthMappersLanguages = ").removesuffix(";\n"))
        self.assertEqual(data["routes"]["/lesson/"], {"en": "/lesson/"})
        self.assertEqual(data["routes"]["/es/"], {"en": "/", "es": "/es/"})


if __name__ == "__main__":
    unittest.main()

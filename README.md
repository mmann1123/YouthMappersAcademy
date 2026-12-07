# YouthMappersAcademy

The [YouthMappers Academy](https://mmann1123.github.io/YouthMappersAcademy/) is an online learning platform designed to equip students, educators, and volunteers with the foundational and advanced skills needed to thrive in the open mapping ecosystem. Whether you’re just beginning your journey with OpenStreetMap (OSM) or seeking to deepen your expertise, our curated modules support learning at every level.

Originally developed to support members of the global YouthMappers network, the Academy now serves a broader audience across the open mapping community. The content spans essential topics—from understanding the OSM ecosystem and using tools like iD Editor and JOSM, to exploring data management, field survey design, and gender considerations in mapping.

The Academy offers two learning tracks:

- **Introductory Track** Explore the basics of OpenStreetMap, tools like the iD Editor, the data model, imagery interpretation, and how to engage in collaborative mapping through platforms like the Tasking Manager.

- **Advanced Track** Deepen your knowledge with advanced JOSM techniques, validation workflows, data export methods, field project planning, and even 3D mapping concepts.

These self-paced modules are designed not only to build practical skills but also to inspire critical thinking and community engagement around open geospatial data. Whether you’re contributing to humanitarian efforts, supporting research, or strengthening your local mapping chapter, the YouthMappers Academy is your gateway to impactful learning and meaningful action.

To access the web book please go to [https://mmann1123.github.io/YouthMappersAcademy/](https://mmann1123.github.io/YouthMappersAcademy/)

## Build the book

Install the dependencies in a Python environment:

```bash
pip install -r requirements.txt
```

Build the English book and any available translations:

```bash
python .github/scripts/build_multilingual.py --strict
```

Serve the generated site locally (opening the HTML as a file will not resolve
the site's absolute asset URLs):

```bash
python -m http.server 8000 --directory _build/html
```

Visit <http://localhost:8000/>. The book uses Jupyter Book 2 and its `myst.yml`
configuration. French, Spanish and Brazilian Portuguese are published under
`fr/`, `es/` and `pt-br/` when translations exist. The language links open the
same page in another language.

Jupyter Book 2 uses new page URLs; the build creates redirects from the old
`.html` URLs, retaining query strings and fragments. GitHub Pages builds set
the correct base path automatically. For a manual build hosted below a path,
pass `--base-url /path` and serve the output at that path. The default local
build uses the domain root.

Some original page metadata contains only a year. Because Jupyter Book 2
otherwise displays that as January 1, the build omits those imprecise dates
from rendered pages while leaving the source files unchanged. Full dates are
rendered normally. The legacy `update` and `updated` metadata fields remain
in the source but are not displayed by Jupyter Book 2.

## Translating

The English Markdown files at the repository root remain the source of truth.
To translate a page, copy it into a language directory with the **same
relative path and filename**, and edit the copy. For example:

```text
intro.md                         # English
languages/es/intro.md            # Spanish
languages/fr/intro.md            # French
languages/pr/intro.md            # Brazilian Portuguese
languages/es/2-Mapping with ID Editor.md
```

Keep image and other relative links as they appear in the English file: each
translated page is built in the same position as its English counterpart and
uses the shared assets. Preserve MyST markup, labels, and cross-references.
Some absolute links point to the English site and should be reviewed.

The builder adds a language to the selector as soon as its directory contains
at least one Markdown file. Pages without a translation fall back to English;
the builder does not translate content or track changes to the English source.
Check translated pages when the English originals change. `pr` is the directory
name for Brazilian Portuguese; its site URL is `pt-br/` and its HTML language
code is `pt-BR`. To add another language, add its directory name, display
name, URL prefix and HTML language code to `LANGUAGES` in
`.github/scripts/build_multilingual.py`.
The v2 theme's built-in interface and the shared table-of-contents group names
remain in English; translating Markdown pages does not translate the theme.

To check the translation workflow locally, run:

```bash
python -m unittest discover -s tests
node --test tests/test_language_switcher.js
python .github/scripts/build_multilingual.py --strict
```

The Spanish introduction and first module are starting examples: their headings
are translated, but their bodies still need translation. Other Spanish pages
fall back to English.
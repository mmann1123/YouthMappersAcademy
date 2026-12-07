# YouthMappersAcademy

The [YouthMappers Academy](https://mmann1123.github.io/YouthMappersAcademy/) is an online learning platform designed to equip students, educators, and volunteers with the foundational and advanced skills needed to thrive in the open mapping ecosystem. Whether you’re just beginning your journey with OpenStreetMap (OSM) or seeking to deepen your expertise, our curated modules support learning at every level.

Originally developed to support members of the global YouthMappers network, the Academy now serves a broader audience across the open mapping community. The content spans essential topics—from understanding the OSM ecosystem and using tools like iD Editor and JOSM, to exploring data management, field survey design, and gender considerations in mapping.

The Academy offers two learning tracks:

- **Introductory Track** Explore the basics of OpenStreetMap, tools like the iD Editor, the data model, imagery interpretation, and how to engage in collaborative mapping through platforms like the Tasking Manager.

- **Advanced Track** Deepen your knowledge with advanced JOSM techniques, validation workflows, data export methods, field project planning, and even 3D mapping concepts.

These self-paced modules are designed not only to build practical skills but also to inspire critical thinking and community engagement around open geospatial data. Whether you’re contributing to humanitarian efforts, supporting research, or strengthening your local mapping chapter, the YouthMappers Academy is your gateway to impactful learning and meaningful action.

To access the web book please go to [https://mmann1123.github.io/YouthMappersAcademy/](https://mmann1123.github.io/YouthMappersAcademy/)

## Build the book

Install the dependencies:

```bash
pip install -r requirements.txt
```

Build the English book and any available translations:

```bash
python .github/scripts/build_multilingual.py --strict
```

Open `_build/html/index.html`. Existing English URLs remain at the site root;
French, Spanish and Brazilian Portuguese are published under `fr/`, `es/` and
`pt-br/` when their catalogs exist. The language links open the same page in
another language. A normal `jupyter-book build .` still builds English only.

## Translating

The English Markdown files remain the source of truth. Jupyter Book 1 uses
Sphinx's [gettext internationalization](https://www.sphinx-doc.org/en/master/usage/advanced/intl.html):
it extracts text from MyST Markdown into one `.pot` template per page, and
translators edit corresponding `.po` catalogs. This retains Markdown source
and lets translation tools track changed messages, but it does **not** accept
an independently translated Markdown file as a translation automatically.
Whole-file language directories would require a separate, custom build and
change-tracking workflow.

Generate or update the catalogs from the repository root:

```bash
jupyter-book build . --builder custom --custom-builder gettext --path-output _build/i18n -W --keep-going
sphinx-intl update -p _build/i18n/_build/gettext -l fr -l es -l pt_BR
```

The separate output directory avoids sharing Sphinx's cached doctrees between
the HTML and gettext builders. For a single language, specify only its `-l`
option. The commands create or update files such as
`locale/fr/LC_MESSAGES/intro.po` and
`locale/es/LC_MESSAGES/1-The OSM Ecosystem.po`. Use `pt_BR`, not `pr`, for
Brazilian Portuguese.

Translate each `msgstr` in a `.po` file using a text editor, a PO editor, or a
translation platform such as Weblate. Preserve MyST markup, links, roles, and
placeholders. Review translations before contributing the `.po` files; do not
commit generated `.mo` files. Sphinx compiles catalogs during the build.
Untranslated or fuzzy messages fall back to English, so a partially translated
page can contain both languages. Running extraction and `sphinx-intl update`
again after English changes marks changed messages for review;
it does not automatically translate them. Some existing absolute links point
to the English site and should be reviewed during translation.

The multilingual builder publishes a language as soon as it finds a `.po` file
in its `locale/<language>/LC_MESSAGES/` directory, even if the catalog is
incomplete. To add another language, add its Sphinx language code, display
name and URL prefix to `LANGUAGES` in `.github/scripts/build_multilingual.py`.
To check the translation workflow locally, run:

```bash
python -m unittest discover -s tests
python .github/scripts/build_multilingual.py --strict
```

Jupyter Book 2 uses a different MyST-based engine rather than Sphinx, and
[multi-language content support is still being developed](https://github.com/jupyter-book/mystmd/issues/1879).
Staying on version 1 allows the Academy to use the established Sphinx catalog
workflow without coupling translation work to a book migration.
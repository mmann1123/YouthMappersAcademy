# YouthMappersAcademy

The [YouthMappers Academy](https://mmann1123.github.io/YouthMappersAcademy/) is an online learning platform designed to equip students, educators, and volunteers with the foundational and advanced skills needed to thrive in the open mapping ecosystem. Whether you’re just beginning your journey with OpenStreetMap (OSM) or seeking to deepen your expertise, our curated modules support learning at every level.

Originally developed to support members of the global YouthMappers network, the Academy now serves a broader audience across the open mapping community. The content spans essential topics—from understanding the OSM ecosystem and using tools like iD Editor and JOSM, to exploring data management, field survey design, and gender considerations in mapping.

The Academy offers two learning tracks:

- **Introductory Track** Explore the basics of OpenStreetMap, tools like the iD Editor, the data model, imagery interpretation, and how to engage in collaborative mapping through platforms like the Tasking Manager.

- **Advanced Track** Deepen your knowledge with advanced JOSM techniques, validation workflows, data export methods, field project planning, and even 3D mapping concepts.

These self-paced modules are designed not only to build practical skills but also to inspire critical thinking and community engagement around open geospatial data. Whether you’re contributing to humanitarian efforts, supporting research, or strengthening your local mapping chapter, the YouthMappers Academy is your gateway to impactful learning and meaningful action.

## Build locally

Install the requirements and build the book with Python 3.11 or later:

```bash
pip install -r requirements.txt
python .github/scripts/build_multilingual.py --strict
python -m http.server 8000 --directory _build/html
```

Open <http://localhost:8000/>. Currently only English is available. When
translations are added, use the language selector to switch between versions
of a page.

## Edit and translate

Lessons are Markdown files in `modules/en/`, with shared images and other
files in `assets/`. Each translation needs its own directory and table of
contents, such as `modules/es/toc.yml`. Paths in a TOC are relative to that
directory.

To translate a lesson:

1. Create a language directory and `toc.yml`, using `modules/en/toc.yml` as a
   starting point. Remove untranslated entries or change them to `../en/`
   paths; the introduction (ID `0`) must remain in the TOC.
2. Copy the English Markdown file into that directory and translate it. The
   filename can change, but keep its leading ID (for example `1-` for module
   1, `0-` for the introduction, or `EX1` for the exercise).
3. Update the corresponding entry in the language's `toc.yml`. Translate its
   project title and group names as needed.
4. Keep the lesson's numbering settings, translate its `title` and
   `short_title`, and preserve its MyST markup and relative `../../assets/`
   links.

An untranslated page can be omitted from the language's TOC or included using
an English path, such as `../en/2-Mapping with ID Editor.md`. A language is
unavailable in the selector on pages omitted from its TOC.

## Publishing

The GitHub Pages workflow builds and publishes the book when `main` changes.
For a manual deployment under a subpath, build with `--base-url /path` and
run `python generate_site_map.py --site-url https://example.org/path/` after
the build.

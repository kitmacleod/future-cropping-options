# Future cropping options (DRAFT)

Draft Quarto pages. Not advice, and not yet checked by specialists.

- Text for each page is in `_content/`. Results tables are in `_tables/`, written by `code/irrigation-and-sunflower.py`.
- Build the site with `quarto render`. Build the single-page copy with `quarto render one-page.qmd`.
- Run `code/crop-rules-check.py` first. It downloads the weather data and writes the original ratings. `code/irrigation-and-sunflower.py` then replaces the sunflower ratings and adds the water figures. Both use paths from the original work folder, so check those before running.

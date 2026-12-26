# Future cropping options (DRAFT)

Draft Quarto pages. Not advice, and not yet checked by specialists.

- Text for each page is in `_content/`. Results tables are in `_tables/`, written by `code/irrigation-and-sunflower.py`.
- Comments and corrections are welcome as GitHub issues.
- Build the site with `quarto render`. Build the single-page copy with `quarto render one-page.qmd`.
- Run `code/crop-rules-check.py` first. It downloads the weather data and writes the original ratings. `code/irrigation-and-sunflower.py` then replaces the sunflower ratings and adds the water figures. Set the environment variable `CS_WORKDIR` to an empty folder and run both from inside it. Results are written to `crop-rules/` and `draft-pages/_tables/` there. The scripts need Python with numpy, pandas, h5py and pyproj, plus curl.
- The built site is in `docs/`, which GitHub Pages serves.

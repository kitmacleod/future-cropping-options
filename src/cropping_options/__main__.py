"""Command line entry point.

python -m cropping_options            work out the results and write the page tables
python -m cropping_options download   fetch the source weather again first (about 25 GB)
"""

import argparse

from cropping_options.pages import write_tables
from cropping_options.results import dryness_and_irrigation, rate_everything
from cropping_options.settings import DATA_FOLDER
from cropping_options.your_land import write_chooser_data


def main() -> None:
    parser = argparse.ArgumentParser(prog="cropping_options", description=__doc__)
    parser.add_argument("step", nargs="?", choices=["run", "download"], default="run")
    step = parser.parse_args().step

    if step == "download":
        # Imported here because only this step needs the download packages.
        from cropping_options.download import download_all

        download_all()

    ratings = rate_everything()
    water = dryness_and_irrigation()
    ratings.to_csv(DATA_FOLDER / "ratings.csv", index=False)
    water.to_csv(DATA_FOLDER / "irrigation-need.csv", index=False)
    write_tables(ratings, water)
    write_chooser_data()
    print(f"Wrote {len(ratings)} ratings to data/ and the page tables to _tables/")


if __name__ == "__main__":
    main()

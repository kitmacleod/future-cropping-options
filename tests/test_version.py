import re
import tomllib

import pytest

from cropping_options.settings import PROJECT_FOLDER

VERSION = tomllib.loads((PROJECT_FOLDER / "pyproject.toml").read_text())["project"]["version"]


def test_the_changelog_starts_with_the_current_version():
    entries = re.findall(
        r"^## (\S+) - (\d{4}-\d{2}-\d{2})$", (PROJECT_FOLDER / "CHANGELOG.md").read_text(), re.M
    )
    assert entries[0][0] == VERSION


@pytest.mark.parametrize("file", ["_quarto.yml", "README.md", "_content/limitations.md"])
def test_readers_see_the_current_version(file):
    major_and_minor = VERSION.rsplit(".", 1)[0]
    shown = re.search(r"v(\d+\.\d+)\b", (PROJECT_FOLDER / file).read_text())
    assert shown and shown[1] == major_and_minor

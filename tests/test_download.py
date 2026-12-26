"""The download step is tested on tiny made-up files, so no internet is needed."""

import io

import numpy as np
import pandas as pd
import pytest

h5py = pytest.importorskip("h5py")
pytest.importorskip("pyproj")

from cropping_options import download  # noqa: E402
from cropping_options.settings import FUTURES, Future  # noqa: E402


@pytest.fixture
def one_location(monkeypatch):
    """Westminster is about 530,086 m east and 179,491 m north on the National Grid."""
    monkeypatch.setattr(download, "LOCATIONS", {"Westminster": (51.4994, -0.1273)})


def small_map(path, values, x_name="x", y_name="y"):
    """A map of 3 by 4 squares. Only the square at row 1, column 2 holds `values`."""
    grid = np.full((len(values), 3, 4), 999.0)
    grid[:, 1, 2] = values
    with h5py.File(path, "w") as file:
        file[x_name] = [528_500, 529_500, 530_500, 531_500]
        file[y_name] = [178_500, 179_500, 180_500]
        file["tasmax"] = grid


@pytest.mark.parametrize(
    "names", [("x", "y"), ("projection_x_coordinate", "projection_y_coordinate")]
)
def test_reads_the_square_nearest_the_location(tmp_path, one_location, names):
    small_map(tmp_path / "map.nc", [280.0, 290.0], *names)
    points = download._read_nearest_squares(tmp_path / "map.nc", "tasmax")
    # The nearest square is centred on 530,500 m east and 179,500 m north.
    assert points.Westminster.tolist() == [280.0, 290.0]


@pytest.mark.parametrize("missing", [-99_999, 1e20])
def test_a_square_with_no_data_is_refused(tmp_path, one_location, missing):
    small_map(tmp_path / "map.nc", [280.0, missing])
    with pytest.raises(ValueError, match="no data"):
        download._read_nearest_squares(tmp_path / "map.nc", "tasmax")


def test_units_are_converted():
    kelvin = pd.DataFrame({"Kent": [273.15, 293.15]})
    assert download._convert(kelvin, "tasmax").Kent.tolist() == pytest.approx([0, 20])
    # 1 mm a day, in kg/m² a second, for February and July.
    rain = pd.DataFrame({"Kent": [1 / 86_400, 1 / 86_400]})
    converted = download._convert(rain, "pr", month=pd.Series([2, 7]))
    assert converted.Kent.tolist() == pytest.approx([28.25, 31])


def test_projected_months_get_the_right_dates(monkeypatch):
    """The source files start in December 1980, which is an easy month to slip by."""
    months_since_start = pd.DataFrame({"Kent": np.arange(100 * 12, dtype=float)})
    monkeypatch.setattr(download, "fetch_points", lambda source: months_since_start)
    table = download.projected_weather([Future("high", "01")], ("hurs",))
    first, last = table.iloc[0], table.iloc[-1]
    assert (first.year, first.month, first.Kent) == (1981, 1, 1)
    assert (last.year, last.month, last.Kent) == (2056, 12, 76 * 12)
    assert first.variable == "humidity_percent"


def test_every_source_file_is_listed_once():
    files = download.all_source_files()
    recorded, projected, evaporation, daily = 3 * 20, 3 * len(FUTURES), 3, 2 * 3 * 7
    assert len(files) == len(set(files)) == recorded + projected + evaporation + daily


def test_points_are_kept_and_the_large_file_deleted(tmp_path, one_location, monkeypatch):
    downloads = []

    def pretend_download(url, destination):
        downloads.append(url)
        small_map(destination, [280.0, 290.0])

    monkeypatch.setattr(download, "DOWNLOAD_CACHE", tmp_path)
    monkeypatch.setattr(download, "_download", pretend_download)
    source = download.SourceFile("https://example.org/map.nc", "tasmax")
    first, second = download.fetch_points(source), download.fetch_points(source)
    pd.testing.assert_frame_equal(first, second)
    assert len(downloads) == 1
    assert [path.name for path in tmp_path.iterdir()] == ["map.csv"]


def test_recorded_months_get_the_right_dates(monkeypatch):
    year_of_months = pd.DataFrame({"Kent": np.arange(1, 13, dtype=float)})
    monkeypatch.setattr(download, "fetch_points", lambda source: year_of_months)
    table = download.recorded_weather()
    assert (table.month == table.Kent).all()
    assert (table.year.min(), table.year.max()) == (2006, 2025)
    assert set(table.variable) == {"tmax_c", "tmin_c", "rain_mm"}


def test_daily_values_get_the_right_dates(monkeypatch):
    days_in_kelvin = pd.DataFrame({"Kent": np.arange(1, 31) + 273.15})
    monkeypatch.setattr(download, "fetch_points", lambda source: days_in_kelvin)
    table = download.daily_sample()
    assert table.Kent.to_numpy() == pytest.approx(table.day.to_numpy())
    assert (table.month.min(), table.month.max()) == (4, 10)
    assert set(table.year) == {2010, 2011, 2012}


class PretendResponse(io.BytesIO):
    def __init__(self, url: str) -> None:
        super().__init__(b"weather")
        self.url = url

    def geturl(self) -> str:
        return self.url


def test_a_failed_download_is_tried_again(tmp_path, monkeypatch):
    attempts = []

    def fails_twice(request, timeout):
        attempts.append(request)
        if len(attempts) < 3:
            raise OSError("connection lost")
        return PretendResponse(request.full_url)

    monkeypatch.setattr(download.urllib.request, "urlopen", fails_twice)
    monkeypatch.setattr(download.time, "sleep", lambda seconds: None)
    download._download("https://example.org/map.nc", tmp_path / "map.nc")
    assert (tmp_path / "map.nc").read_bytes() == b"weather"


def test_download_gives_up_after_three_attempts(tmp_path, monkeypatch):
    attempts = []

    def always_fails(request, timeout):
        attempts.append(request)
        raise OSError("connection lost")

    monkeypatch.setattr(download.urllib.request, "urlopen", always_fails)
    monkeypatch.setattr(download.time, "sleep", lambda seconds: None)
    with pytest.raises(OSError, match="connection lost"):
        download._download("https://example.org/map.nc", tmp_path / "map.nc")
    assert len(attempts) == 3


def test_a_login_page_is_not_mistaken_for_weather(tmp_path, monkeypatch):
    def sent_to_login(request, timeout):
        return PretendResponse("https://example.org/login/?next=map.nc")

    monkeypatch.setattr(download.urllib.request, "urlopen", sent_to_login)
    with pytest.raises(RuntimeError, match="CEDA_TOKEN"):
        download._download("https://example.org/map.nc", tmp_path / "map.nc")


@pytest.mark.parametrize(("token", "header"), [("abc", "Bearer abc"), (None, None)])
def test_the_ceda_token_is_sent_only_if_there_is_one(tmp_path, monkeypatch, token, header):
    sent = []

    def record_header(request, timeout):
        sent.append(request.get_header("Authorization"))
        return PretendResponse(request.full_url)

    monkeypatch.setattr(download.urllib.request, "urlopen", record_header)
    monkeypatch.delenv("CEDA_TOKEN", raising=False)
    if token:
        monkeypatch.setenv("CEDA_TOKEN", token)
    download._download("https://example.org/map.nc", tmp_path / "map.nc")
    assert sent == [header]

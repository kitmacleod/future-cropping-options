"""Which open map of field outlines matches real English farm parcels best?

Not used in the crop ratings. It supports the choice of field outlines for the
planned app. We take six 10 km squares and ask, for each official parcel point
(Rural Payments Agency), whether it falls inside a mapped outline and whether it
has that outline to itself. The higher the second figure, the better the map
separates neighbouring fields.

Maps compared:
- Fields of The World global map, 2025 (read over the internet, only the parts needed)
- UKFields (https://zenodo.org/records/11110206, a 234 MB download)

Run with: python checks/field_outlines.py
"""

import io
import re
import time
import urllib.request

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer
from shapely import STRtree

from cropping_options.settings import DOWNLOAD_CACHE

SQUARE_SIDE_M = 10_000
# South-west corner of each square, British National Grid, in metres.
SQUARES = {
    "Cambridgeshire arable": (540_000, 250_000),
    "Lincolnshire arable": (500_000, 360_000),
    "Vale of York mixed": (450_000, 460_000),
    "Herefordshire mixed": (340_000, 240_000),
    "Devon grass": (280_000, 110_000),
    "Cheshire grass": (360_000, 360_000),
}
UTM_ZONES = (30, 31)  # the two map zones that cover England

FIELDS_OF_THE_WORLD = (
    "https://data.source.coop/ftw/global-data-2e/vector/2025/zone={zone}/utm{zone}.parquet"
)
UKFIELDS = "https://zenodo.org/api/records/11110206/files/ukfields.parquet/content"
PARCEL_DATASET = "93a2433d-054a-484c-aec4-4e2ce9d7f2a9"
PARCEL_POINTS = (
    f"https://environment.data.gov.uk/geoservices/datasets/{PARCEL_DATASET}/wfs"
    "?service=WFS&version=2.0.0&request=GetFeature"
    f"&typeNames=dataset-{PARCEL_DATASET}:RPA_Parcel_Points_England"
    "&srsName=EPSG:27700&outputFormat=application/gml%2Bxml;%20version=3.2&sortBy=id"
)
PARCELS_PER_PAGE = 2000

TO_DEGREES = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)
TO_NATIONAL_GRID = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)


class RemoteFile(io.RawIOBase):
    """A file on a web server, read a piece at a time.

    The global map is far too large to download, but pyarrow can pick out the
    parts it needs if it can jump around in the file.
    """

    ATTEMPTS = 4

    def __init__(self, url: str) -> None:
        self.url = url
        self.position = 0
        request = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(request, timeout=60) as response:
            self.size = int(response.headers["Content-Length"])

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.position

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        start = {io.SEEK_SET: 0, io.SEEK_CUR: self.position, io.SEEK_END: self.size}[whence]
        self.position = start + offset
        return self.position

    def read(self, count: int = -1) -> bytes:
        end = self.size if count < 0 else min(self.position + count, self.size)
        if end <= self.position:
            return b""
        request = urllib.request.Request(
            self.url, headers={"Range": f"bytes={self.position}-{end - 1}"}
        )
        for attempt in range(1, self.ATTEMPTS + 1):
            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    data = response.read()
                break
            except OSError:
                if attempt == self.ATTEMPTS:
                    raise
                time.sleep(2)
        self.position += len(data)
        return data

    def readinto(self, buffer) -> int:
        data = self.read(len(buffer))
        buffer[: len(data)] = data
        return len(data)


def square_in_degrees(easting: int, northing: int) -> tuple[float, float, float, float]:
    """West, south, east and north limits of a square, in degrees."""
    corners = np.array(
        [
            TO_DEGREES.transform(easting + right, northing + up)
            for right in (0, SQUARE_SIDE_M)
            for up in (0, SQUARE_SIDE_M)
        ]
    )
    return (*corners.min(axis=0), *corners.max(axis=0))


def fields_of_the_world() -> dict[str, np.ndarray]:
    """The global map's outlines in each square, on the British National Grid."""
    found: dict[str, list[np.ndarray]] = {name: [] for name in SQUARES}
    for zone in UTM_ZONES:
        file = pq.ParquetFile(RemoteFile(FIELDS_OF_THE_WORLD.format(zone=zone)))
        blocks = _block_limits(file)
        for name, corner in SQUARES.items():
            west, south, east, north = square_in_degrees(*corner)
            overlapping = np.flatnonzero(
                (blocks[:, 0] < east)
                & (blocks[:, 2] > west)
                & (blocks[:, 1] < north)
                & (blocks[:, 3] > south)
            )
            if not len(overlapping):
                continue
            table = file.read_row_groups(overlapping.tolist(), columns=["geometry"])
            as_bytes = table["geometry"].combine_chunks().cast(pa.binary())
            outlines = shapely.from_wkb(as_bytes.to_numpy(zero_copy_only=False))
            in_square = shapely.intersects(outlines, shapely.box(west, south, east, north))
            found[name].append(outlines[in_square])
    return {
        name: shapely.transform(np.concatenate(parts), _degrees_to_national_grid)
        for name, parts in found.items()
    }


def _block_limits(file: pq.ParquetFile) -> np.ndarray:
    """West, south, east and north limits of each block of rows, from the file's index."""
    metadata = file.metadata
    first_block = metadata.row_group(0)
    column_number = {first_block.column(i).path_in_schema: i for i in range(metadata.num_columns)}

    def limit(block: int, column: str, which: str) -> float:
        statistics = metadata.row_group(block).column(column_number[column]).statistics
        return getattr(statistics, which)

    return np.array(
        [
            [
                limit(block, "bbox.xmin", "min"),
                limit(block, "bbox.ymin", "min"),
                limit(block, "bbox.xmax", "max"),
                limit(block, "bbox.ymax", "max"),
            ]
            for block in range(metadata.num_row_groups)
        ]
    )


def _degrees_to_national_grid(points: np.ndarray) -> np.ndarray:
    return np.column_stack(TO_NATIONAL_GRID.transform(points[:, 0], points[:, 1]))


def ukfields() -> np.ndarray:
    """Every UKFields outline, already on the British National Grid."""
    path = DOWNLOAD_CACHE / "ukfields.parquet"
    if not path.exists():
        DOWNLOAD_CACHE.mkdir(exist_ok=True)
        urllib.request.urlretrieve(UKFIELDS, path)
    table = pq.read_table(path, columns=["geometry"])
    return shapely.from_wkb(table["geometry"].to_numpy(zero_copy_only=False))


def parcel_points(easting: int, northing: int) -> np.ndarray:
    """Official parcel points in a square, as an array of eastings and northings."""
    limits = f"{easting},{northing},{easting + SQUARE_SIDE_M},{northing + SQUARE_SIDE_M}"
    points: list[tuple[str, str]] = []
    while True:
        url = (
            f"{PARCEL_POINTS}&bbox={limits},urn:ogc:def:crs:EPSG::27700"
            f"&count={PARCELS_PER_PAGE}&startIndex={len(points)}"
        )
        with urllib.request.urlopen(url, timeout=120) as response:
            page = re.findall(r"<gml:pos[^>]*>([\d.]+) ([\d.]+)", response.read().decode())
        points += page
        if len(page) < PARCELS_PER_PAGE:
            return np.unique(np.array(points, float), axis=0)


def compare(parcels: np.ndarray, outlines: np.ndarray) -> str:
    """Share of parcels inside an outline, and share with an outline to themselves."""
    parcel, outline = STRtree(outlines).query(shapely.points(parcels), predicate="within")
    parcels_in_outline = np.bincount(outline, minlength=len(outlines))
    inside = np.unique(parcel).size / len(parcels)
    alone = np.unique(parcel[parcels_in_outline[outline] == 1]).size / len(parcels)
    return f"inside an outline {inside:.0%}, outline to itself {alone:.0%}"


def main() -> None:
    global_outlines = fields_of_the_world()
    uk_outlines = ukfields()
    uk_index = STRtree(uk_outlines)
    margin = 2_000  # metres, so outlines that cross the edge are kept
    for name, (easting, northing) in SQUARES.items():
        parcels = parcel_points(easting, northing)
        surroundings = shapely.box(
            easting - margin,
            northing - margin,
            easting + SQUARE_SIDE_M + margin,
            northing + SQUARE_SIDE_M + margin,
        )
        nearby = uk_outlines[uk_index.query(surroundings, predicate="intersects")]
        print(f"{name}: {len(parcels)} parcels")
        print(f"  Fields of The World 2025: {compare(parcels, global_outlines[name])}")
        print(f"  UKFields: {compare(parcels, nearby)}")


if __name__ == "__main__":
    main()

"""
This script uses the Open Buildings dataset from Google to extract the building polygons within the Lima Metropolitan
Area and store those in the GeoJSON format.
"""

import pathlib

import geopandas as gpd
import pandas as pd


def extract_lima_buildings(
    src_path: pathlib.Path,
    lima_extent: pathlib.Path,
    dest_path: pathlib.Path,
) -> None:
    """
    Extract the buildings from the Open Buildings dataset. This dataset is stores at src_path.
    A path to a geodataset on the Lima Metropolitan Area must be provided as lima_extent argument.
    The location of the resulting GeoJSON-file (including the name) is determined by the dest_path.
    """
    buildings = pd.read_csv(
        src_path,
        sep=",",
        engine="python",
        on_bad_lines="warn",  # tolerated, because only one bad line existing
    )
    buildings["geometry"] = gpd.GeoSeries.from_wkt(
        buildings["geometry"],
        crs="epsg:4326",
    )
    buildings_gdf = gpd.GeoDataFrame(buildings, geometry="geometry")
    districts_lima = gpd.read_file(lima_extent)
    buildings_lima = gpd.sjoin(buildings_gdf, districts_lima)
    buildings_lima.to_file(dest_path, driver="GeoJSON")

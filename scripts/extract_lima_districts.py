"""
This script extracts the districts within the Lima Metropolitan Area from the raw data source
and converts the format to GeoJSON.
"""

import pathlib

import geopandas as gpd


def extract_lima_districts(
    src_path: pathlib.Path,
    dest_path: pathlib.Path,
) -> None:
    """
    Filter the district dataset (located at src_path) to only get the districts of Lima Metropolitan Area.
    Then store them as GeoJSON at the specified dest_path.
    """
    districts_peru = gpd.read_file(src_path)
    districts_lima_metro = districts_peru.loc[
        districts_peru["nombprov"] == "LIMA"
    ]
    districts_lima_metro.to_file(dest_path, driver="GeoJSON")

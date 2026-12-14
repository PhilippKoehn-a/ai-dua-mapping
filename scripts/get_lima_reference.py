"""
This script compiles the reference dataset for deprived urban areas in the Lima Metropolitan Area.
The result can be visually inspected via the created map under /figures/deprivation_lma.png.
"""

import os
import pathlib

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from extract_lima_buildings import extract_lima_buildings
from extract_lima_districts import extract_lima_districts
from process_census_data import get_deprivation_table

AREA_OF_INTEREST_OUTPUT_PATH = (
    pathlib.Path("..") / "data" / "raw" / "aoi" / "lima_peru_aoi.geojson"
)
DEPRIVATION_THRESHOLD = 100  # column "deprivation" must have a value greater or equal to this constant for the district to be considered as deprived
PROCESSED_BUILDINGS_PATH = (
    pathlib.Path("..")
    / "input"
    / "processed"
    / "buildings"
    / "buildings_lima_metro.geojson"
)
PROCESSED_CENSUS_PATH = (
    pathlib.Path("..")
    / "input"
    / "processed"
    / "census"
    / "urban_deprivation_lima_metro.csv"
)
PROCESSED_DISTRICTS_PATH = (
    pathlib.Path("..")
    / "input"
    / "processed"
    / "districts"
    / "districts_lima_metro.geojson"
)
REFERENCE_DATA_OUTPUT_PATH = (
    pathlib.Path("..")
    / "data"
    / "raw"
    / "reference_data"
    / "lima_peru_reference_2025.geojson"
)

if __name__ == "__main__":
    if not os.path.exists(PROCESSED_DISTRICTS_PATH):
        print("[1/7]: Extract Lima districts...")
        extract_lima_districts(
            pathlib.Path("..")
            / "input"
            / "raw"
            / "districts"
            / "DISTRITO.gpkg",
            PROCESSED_DISTRICTS_PATH,
        )
    lima_districts = gpd.read_file(PROCESSED_DISTRICTS_PATH)
    lima_districts.to_file(AREA_OF_INTEREST_OUTPUT_PATH, driver="GeoJSON")
    if not os.path.exists(PROCESSED_BUILDINGS_PATH):
        print("[2/7]: Extract Open Buildings for Lima districts...")
        extract_lima_buildings(
            pathlib.Path("..")
            / "input"
            / "raw"
            / "buildings"
            / "911_buildings.csv",
            PROCESSED_DISTRICTS_PATH,
            PROCESSED_BUILDINGS_PATH,
        )
    lima_buildings = gpd.read_file(PROCESSED_BUILDINGS_PATH)
    del lima_buildings[
        "index_right"
    ]  # delete residual column from earlier join operation to enable subsequent join
    if not os.path.exists(PROCESSED_CENSUS_PATH):
        print("[3/7]: Compute deprivation indices on district level...")
        deprivation_table = get_deprivation_table()
        deprivation_table.to_csv(PROCESSED_CENSUS_PATH)
    else:
        deprivation_table = pd.read_csv(PROCESSED_CENSUS_PATH).set_index("No")
    lima_districts["ubigeo"] = lima_districts["ubigeo"].astype(
        "int"
    )  # change type for future index, so that types of indices match for join
    lima_districts.set_index("ubigeo", inplace=True)
    print("[4/7]: Join deprivation information on districts...")
    lima_districts = lima_districts.join(deprivation_table)
    lima_districts["deprived"] = (
        lima_districts["deprivation"] >= DEPRIVATION_THRESHOLD
    )
    print("[5/7]: Create map on deprivation and store it under /figures ...")
    _, (continious, discrete) = plt.subplots(
        nrows=1,
        ncols=2,
        figsize=(12.25, 7.5),
    )
    lima_districts.plot(
        ax=continious,
        column="deprivation",
        legend=True,
        cmap="OrRd",
        edgecolors="black",
        linewidth=0.3,
    )
    lima_districts.plot(
        ax=discrete,
        column="deprived",
        legend=True,
        categorical=True,
        edgecolors="black",
        linewidth=0.3,
    )
    continious.set_title("Deprivation (continiuous) in 2025")
    discrete.set_title("Deprivation (discrete) in 2025")
    plt.savefig(
        pathlib.Path("..") / "figures" / "deprivation_lma.png",
        format="png",
    )
    lima_districts_deprived = lima_districts.loc[lima_districts["deprived"]]
    assert isinstance(lima_districts_deprived, gpd.GeoDataFrame)
    print("[6/7]: Spatially join lima buildings with deprived districts...")
    deprived_urban_areas = gpd.sjoin(lima_buildings, lima_districts_deprived)
    print(f"[7/7]: Save reference dataset to {REFERENCE_DATA_OUTPUT_PATH}...")
    deprived_urban_areas.to_file(REFERENCE_DATA_OUTPUT_PATH, driver="GeoJSON")

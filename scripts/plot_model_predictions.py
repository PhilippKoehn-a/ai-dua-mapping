"""
This script computes a figure which compares the results of the DUA predictions based on the three investigated models.
In the maps, the darker the reddish color, the more often the pixel got classified by the model as DUA.
The maps were obtained after masking the original output rasters to only the pixels which were predicted as DUA (cell-value 3).
Then, the rasters are added up to obtain the number of runs for each model in which the model categorised the pixel area as DUA.
"""

import pathlib

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import rasterio

FIGURE_OUTPUT_PATH = pathlib.Path("..") / "figures" / "model_comparison.png"


def imagery_from(imagery_path: pathlib.Path, model: str) -> bool:
    """Check if the image under imagery_path was created by the passed model."""
    return model in imagery_path.name


def get_imagery_for_model(model: str, imagery_folder: pathlib.Path) -> list:
    """
    Retrieve a list of pathlib.Path instances which display the paths of the classification
    images derived from the passed model.
    """
    return list(
        filter(
            lambda file_name: imagery_from(file_name, model),
            imagery_folder.iterdir(),
        )
    )


def aggregate_model_imagery(model: str, ax):
    """
    Compute an aggregation raster map over all the classification rasters genereated by employing the model.
    Then, place this map on the passed ax (matplotlib.axes.Axes instance).
    """
    model_imagery_paths = get_imagery_for_model(
        model,
        pathlib.Path("../output/"),
    )
    lima_districts = gpd.read_file(
        pathlib.Path("..") / "input" / "backup" / "lima_peru_aoi.geojson"
    )
    dua_rasters = []
    for model_classification in model_imagery_paths:
        with rasterio.open(model_classification, "r") as classification_file:
            bounds = classification_file.bounds
            extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]
            classification = classification_file.read(1)
            reclassified = np.where(classification == 3, 1, 0)
            dua_rasters.append(reclassified)
    count_map = sum(dua_rasters)
    ax.imshow(count_map, cmap="Reds", extent=extent)
    lima_districts.plot(
        ax=ax,
        edgecolor="black",
        linewidth=0.5,
        facecolor="none",
    )
    ax.set_title(model)
    ax.set_xticks([])
    ax.set_yticks([])


if __name__ == "__main__":
    models = ["mbcnn", "fcndk6", "unet"]
    fig, axs = plt.subplots(nrows=1, ncols=3)
    for model, ax in zip(models, axs):
        aggregate_model_imagery(model, ax)
    plt.savefig(FIGURE_OUTPUT_PATH, format="png")

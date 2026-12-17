import pathlib

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import rasterio

FIGURE_OUTPUT_PATH = pathlib.Path("..") / "figures" / "model_comparison.png"


def imagery_from(imagery_path: pathlib.Path, model: str) -> bool:
    return model in imagery_path.name


def get_imagery_for_model(model: str, imagery_folder: pathlib.Path):
    return list(
        filter(
            lambda file_name: imagery_from(file_name, model),
            imagery_folder.iterdir(),
        )
    )


def aggregate_model_imagery(model: str, ax):
    model_imagery_paths = get_imagery_for_model(model, pathlib.Path("rasters/"))
    lima_districts = gpd.read_file("districts_lima_metro.geojson")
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
    lima_districts.plot(ax=ax, edgecolor="black", facecolor="none")
    ax.set_title(model)
    ax.set_xticks([])
    ax.set_yticks([])


if __name__ == "__main__":
    models = ["mbcnn", "fcndk6", "unet"]
    fig, axs = plt.subplots(nrows=1, ncols=3)
    for model, ax in zip(models, axs):
        aggregate_model_imagery(model, ax)
    plt.savefig(FIGURE_OUTPUT_PATH, format="png")

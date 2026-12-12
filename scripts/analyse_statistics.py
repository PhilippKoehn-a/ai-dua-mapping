"""
This script converts the retrieved records from the model runs into samples for the subsequrnt statistical analysis.
It uses an implemented version of the Kruskal-Wallis test to determine whether the differences between the groups (models)
are significant in the context of our research design. Further, the outcomes are plotted and stored for the report.
"""

import json
import math
import pathlib

import matplotlib.pyplot as plt
import scipy.stats

STATISTICS_JSON_FILE_PATH = pathlib.Path("..") / "statistics.json"
SIGNIFICANCE_LEVEL = 0.01


def load_statistics_from_json() -> dict:
    """Load the gathered statistics from the JSON-file."""
    try:
        with open(STATISTICS_JSON_FILE_PATH, "r") as statistics_json_file:
            stats = json.load(statistics_json_file)
        return stats
    except FileNotFoundError:
        print(
            "Statistics were not collected. Please run the models before calling this script."
        )
        return {}


def raw_statistics_are_valid(raw_statistics: dict) -> bool:
    """
    Test the validity of the obtained statistics JSON-file.
    To be valid, the file must capture all the 5 required features.
    For each of the model, the number of samples from each feature must be equal, since each feature must be captured in each model run.
    """
    for _, features in raw_statistics.items():
        if len(features) != 5:
            return False
        features_samples = [
            feature_sample for _, feature_sample in features.items()
        ]
        sample_sizes = set(map(lambda x: len(x), features_samples))
        if len(sample_sizes) != 1:
            return False
    return True if len(raw_statistics) == 3 else False


def get_f1_score(precision: float, recall: float) -> float:
    """Calculate the F1-score for the passed precision and recall."""
    return 2 * (precision * recall / precision + recall)


def transform_statistics_to_samples(raw_statistics: dict) -> dict:
    """
    Transform the raw statistics into the sample variables for the hypotheses tests.
    Return a new dictionary, wherein the keys are the model names and the values are lists of tuples.
    The number of tuples depicts the sample size, i.e. number of runs for the respective model.
    The first entry of the tuple captures the efficiency of the run as a function of the F1-score
    and the computation time (training and classification).
    The second value of each tuple represents the derived SDG 11.1.1 indicator.
    """
    samples = {model_name: [] for model_name in raw_statistics}
    for model in samples:
        sample_size = len(raw_statistics[model]["precision"])
        for i in range(sample_size):
            f1_score_for_run = get_f1_score(
                raw_statistics[model]["precision"][i],
                raw_statistics[model]["recall"][i],
            )
            run_efficiency = f1_score_for_run / math.log2(
                raw_statistics[model]["runtimeTraining"][i]
                + raw_statistics[model]["runtimeClassification"][i]
            )
            samples[model].append(
                (run_efficiency, raw_statistics[model]["sdg"][i])
            )
    return samples


def save_plot_for_samples(
    samples: list,
    p_value: float,
    labels: list,
    file_name: str,
    title: str,
    x_label: str,
    y_label: str,
) -> None:
    """
    Save a plot of the recorded samples in the file file_name in the folder figures.
    The p-value of the statistical analysis will be displayed at the top-right of the figure.
    """
    _, ax = plt.subplots(figsize=(10, 5))
    colors = ["#bebada", "#8dd3c7", "#fb8072"]
    ax.set_title(title)
    for i, sample in enumerate(samples):
        ax.scatter(
            [i + 1] * len(sample),
            sample,
            color=colors[i],
            s=40,
            zorder=2,
            edgecolors="black",
        )
        ax.set_xticks([i + 1 for i in range(len(labels))])
    ax.text(
        0.85,
        0.95,
        (
            rf"$p \leq {SIGNIFICANCE_LEVEL}$"
            if p_value <= SIGNIFICANCE_LEVEL
            else rf"$p = {p_value:.2f}$"
        ),
        transform=ax.transAxes,
        fontsize=12,
        ha="right",
        va="top",
        bbox=dict(
            facecolor="white",
            edgecolor="black",
            boxstyle="round,pad=0.25",
        ),
    )
    ax.set_ylabel(y_label)
    ax.set_xticklabels(labels)
    ax.yaxis.grid(True)
    ax.set_xlabel(x_label)
    plt.savefig(
        pathlib.Path("..") / "figures" / f"{file_name}.png",
        format="png",
    )


if __name__ == "__main__":
    print("[1/4]: Load statistics from JSON...")
    statistics = load_statistics_from_json()
    if raw_statistics_are_valid(statistics):
        print("[2/4]: Transform statistics into samples...")
        samples = transform_statistics_to_samples(statistics)
        efficiency_samples = []
        sdg_samples = []
        for model, sample in samples.items():
            efficiency_samples.append([s[0] for s in sample])
            sdg_samples.append([s[1] for s in sample])
        print("[3/4]: Perform Kruskal-Wallis test for hypotheses...")
        _, p_value_efficiency = scipy.stats.kruskal(*efficiency_samples)
        _, p_value_sdg = scipy.stats.kruskal(*sdg_samples)
        print(
            f"Efficiency of DUA detection varies significantly between the models? { p_value_efficiency <= SIGNIFICANCE_LEVEL}"
        )
        print(
            f"Derived SDG 11.1.1 indicator value is contingent upon the used AI-model? {p_value_sdg <= SIGNIFICANCE_LEVEL}"
        )
        print("[4/4]: Save scatterplots of results...")
        save_plot_for_samples(
            efficiency_samples,
            p_value_efficiency,
            [model_name for model_name, _ in samples.items()],
            "efficiency",
            "Efficiency of DUA Mapping by Model",
            "Model",
            "Efficiency",
        )
        save_plot_for_samples(
            sdg_samples,
            p_value_sdg,
            [model_name for model_name, _ in samples.items()],
            "sdg_indicators",
            "SDG 11.1.1 Indicators Derived by Model",
            "Model",
            "SDG 11.1.1 Indicator",
        )
    else:
        print(
            "Inconsistent statistics: An error occurred while collecting metrics."
            "For each model, 5 metrics must be captured, whereby their intra-model sample size must be equal."
            "Statistics look like this:\n"
            f"{statistics}"
        )

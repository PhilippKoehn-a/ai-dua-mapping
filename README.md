# Cross-Model Analysis of AI-based Deprived Urban Area Detection: A Case Study in the Lima Metropolitan Area
This replication study grounds on a paper from [Tareke et al. (2026)](https://doi.org/10.1016/j.rse.2026.115272) and was crafted during an university course on open science and data mastery at the University of Twente (ITC). The paper of the foundational study is termed "User and data-centric artificial intelligence for mapping and benchmarking
urban deprivation for a global sample of cities". For details on the study, please have a look on the original paper and the [final report](docs/report.pdf) of this project. The goal of this study was to extrapolate the methods proposed by Tareke et al. (2026) to a new urban context, namely the [Lima Metropolitan Area](https://en.wikipedia.org/wiki/Lima_metropolitan_area). The detailed design of our study can be found in the [pre-registration](docs/pre_registration.pdf). The main objective of this study was to investigate two hypotheses:

1.  The selection of the MB-CNN architecture is optimal in the case of our
investigated area (i.e. it delivers an output of highest possible
efficiency) to identify deprived urban areas (DUAs).
1. The [SDG 11.1.1](https://sdg-indikatoren.de/en/11-1-1/) assessment is contingent upon
the deep learning model employed.

For more context on the study, please read the [final report](docs/report.pdf) of this study. This documentation instead focuses on outlining the repository structure and the instructions to reproduce our results.

## Repository Structure
This repository is based on the [repository](https://github.com/IDEAtlas/ai-dua-mapping) of the authors of the original study. However, during our investigation, we altered the legacy codebase and added new scripts and folders. The following elements were added and/or modified in comparison to the original repository:

- `/docs`: This folder consists of the pre-registration and the final report of this study. These documents provide details on the study design, outcomes and justifications.
- `/input`: All the external datasets which were used during our study (case study specific datasets to compile the reference dataset and backups).
  - `/backup`: Datasets, whose computation takes longer. If the user does not want to compute this datasets from scratch, these cached datasets can be used to continue faster in the reproduction process.
  - `/processed`: Intermediate results from operations on raw input datasets.
  - `/raw`: Raw (unmodified) input datasets, which were fetched from external sources.
- `/scripts`: This folder contains all the scripts which were added by ourselves. These scripts feature different functionalities (e.g. computation of the reference dataset, statistical analysis, capturing of model performance metrics). Detailed descriptions on the functionality of each script are available on top of the scripts.
- `/output`: In this folder, all the model classification raster datasets will be stored.
  - `/project`: This folder contains all the results which were created during the original analysis.
    - `/rasters`: The classification maps from the original analysis.
    - `project_statistics.json`: This file represents the raw metrics which were collected during the original analysis. If you reproduce the study, these metrics will be stored at the repositories root under `statistics.json`.
- `/figures`: The report contains figures, which were crafted programmatically and get stored in this folder. All figures are provided in the PNG-format.
  - `/project`: This foldr contains the figures obtained from the original works results.

## Instructions for Reproduction
This study puts emphasis on the [FAIR principles](https://www.gofair.foundation/fair-principles) of open science. Therefore, we ensure that our finsings can be reproduced and thus a better comprehensibility is given. Please follow the steps below to reproduce this study.

### 1. Clone the repository

```bash
git clone https://github.com/IDEAtlas/ai-dua-mapping.git
```
### 2. Navigate to the root of the repository

```bash
cd ai-dua-mapping
```

### 3. Set up the environment
You can execute the code using either Conda or Docker. Please ensure your preferred tool is already installed on your computer before following the specific instructions for your chosen environment below.
#### Option 3.1 Setup with Conda

  ```bash
  python setup.py --conda
  conda activate ideatlas
  ```
#### Option 3.2 Setup with Docker

  ```bash
  python setup.py --docker
  docker exec -it ideatlas bash
  ```
### 4. Get the reference dataset
You can either compute the reference dataset from scratch or use a pre-computed version provided, since the computation time can be high.
#### Option 4.1 Compute the reference dataset from scratch

```bash
cd scripts
python get_lima_reference.py
```
If you follow the instruction above, the resulting reference dataset will be automatically stored at the correct location for the next steps (`data/raw/reference_data/`). The area of interest will also be computed and provided in `data/raw/aoi/`. See the [final report](docs/report.pdf) for the detailed computational and geospatial methods.
#### Option 4.2 Use the pre-computed reference dataset
You find the pre-computed reference dataset under `input/backup/lima_peru_reference_2025.geojson`. To continue, please copy this file to `data/raw/reference_data/`. The backup folder also contains the extent of the area of interest (`input/backup/lima_peru_aoi.geojson`). Please store this file under the folder `data/raw/aoi/` before proceeding.

### 5. Collect the samples
To collect the samples for the analysis, execute the following steps to obtain one sample set. To get more samples, repeat the workflow below.

**Note:** The results from the [report](docs/report.pdf) were retrieved after the conduction of five iterations for each of the investigated models. To reproduce and verify our findings, we therefore recommend to also perform five iterations per model.

**Note:** The first iteration comes with a large computational overhead, since the software fetches satellite imagery of the area of interest. This can be bypassed by copying the folders contained in `INSERT FOLDER NAME IN ZENODO HERE` into the folder `data/raw/`.

The models can be selected with the command line argument `--model`. So, repeat the subsequent steps as often as you would like for ewach model to get samples for each model (`--model mbcnn`, `--model fcndk6` and `--model unet`). In the explanation of the substeps, `ITERATION_NUMBER` is a placeholder for the current iteration and `MODEL_NAME` is a placeholder for the model used. Thus, please replace those values after copying the command to your command line before execution.

#### 5.1 Train the model
First, the model must be trained. This means the weights of the neural network must be created. The investigated models use different modalities, which are configured in the `config.yaml`. Before the training, make sure the configuration is set up correctly for the used model. For the MB-CNN (`--model mbcnn`), the configuration must start with

```yaml
# Input modality specification
DATASET:
  - S2
  - BD

IN_SHAPE:
  S2: [128, 128, 10]
  BD: [128, 128, 1]
```
For the FCNDK6 (`--model fcndk6`) and U-Net (`--model unet`), the configuration must look like this:

```yaml
# Input modality specification
DATASET:
  - S2

IN_SHAPE:
  S2: [128, 128, 10]
```
Save the correct configuration file. Then, navigate to `ai-dua-mapping` and run

```bash
python main.py --task train --city lima --country peru --year 2025 --run ITERATION_NUMBER --model MODEL_NAME
```
During the very first run, the execution will take longer, because the data must be separated into test, training and validation patches.

#### 5.2 Classify the area
You will find a file `lima_peru.*.MODEL_NAME.weights.h5` in the folder `checkpoint` after the training. The `*` is a placeholder and will in your give further information about the modalities (either `s2.bd` or `s2`). This file represents the trained weights from 5.1. Now, classify the Lima Metropolitan Area by running

```bash
python main.py --task classify --city lima --country peru --year 2025 --weights checkpoint/lima_peru.*.MODEL_NAME.weights.h5 --run ITERATION_NUMBER --model MODEL_NAME
```
This will create the classification raster at `output/lima_peru.*.MODEL_NAME.2025.runITERATION_NUMBER.tif`.

#### 5.3 Obtain the SDG 11.1.1 indicator
After obtaining the model classification, you can collect the SDG 11.1.1 metric from the results. For this, run
```bash
python main.py --task sdg_stats --city lima --country peru --year 2025 --run ITERATION_NUMBER --model MODEL_NAME
```

#### 5.4 Remove files to prepare for next iteration
Ultimately, you created some files which must be deleted before starting with a new iteration. Please delete `checkpoint/lima_peru.*.MODEL_NAME.weights.h5` to ensure a full new training will start in every iteration. Now, you can start again with [5.1](#51-train-the-model).

**Note:** If you change the model in the next run, please ensure that the configuration (`config.yaml`) is correctly setup (see [5.1](#51-train-the-model)).

### 6. Perform the statistical analysis of the samples
For the statistical analysis, first navigate into the `scripts` folder. Then, run the script responsible for the analysis.

```bash
cd scripts
python analyse_statistics.py
```
This script will directly evaluate the captured metrics from the model runs, which are stored in the file `statistics.json`. This file captures the results from your individual runs. You also have the option to use exactly the results which were obtained during the analysis for the report. This raw data can be found under `output/project/project_statistics.json`.

The result of the hypothesis tests will be displayed in the console. Further, two figures (`/figures/efficiency.png` for the first hypothesis and `figures/sdg_indicators.png` for the second hypothesis) will be created and stored under the `figures` folder. These figures summarise the results for both hypotheses. For the evaluation of the results, please have a look at the [final report](docs/report.pdf).

*Note:* Due to this analysis containing non-deterministic elements (e.g. random seeds), your output figures will slightly derive from the ones featured in the report. Nevertheles, the results of the statistical hypothesis tests should be the same. You can compare your generated figures with the figures obtained in the original study. The latter are shown in the report and located under `figures/project`

### 7. Create raster maps
The report showcases the distribution of DUAs and the number of runs a patch was classified as DUA. These maps were created programmatically and are available under `figures/project/project_model_comparison.png`. To create these maps from your own results, run

```bash
cd scripts
python plot_model_predictions.py
```
The resulting plot will be saved under `figures/model_comparison.png`.

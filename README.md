# Cross-Model Analysis of AI-based Deprived Urban Area Detection: A Case Study in the Lima Metropolitan Area
This replication study grounds on a paper from [Tareke et al. (2026)](https://doi.org/10.1016/j.rse.2026.115272) and was crafted during an university course on open science and data mastery. The paper of the foundational study is termed "User and data-centric artificial intelligence for mapping and benchmarking
urban deprivation for a global sample of cities". For details on the study, please have a look on the original paper and the [final report](docs/report.pdf) of this project. The goal of this study was to extrapolate the methods proposed by Tareke et al. (2026) to a new urban context, namely the [Lima Metropolitan Area](https://en.wikipedia.org/wiki/Lima_metropolitan_area). The detailed design of our study can be found in the [pre-registration](docs/pre_registration.pdf). The main objective of this study was to investigate two hypotheses:

1.  The selection of the MB-CNN architecture is optimal in the case of our
investigated area (i.e. it delivers an output of highest possible
efficiency) to identify deprived urban areas (DUAs).
1. The [SDG 11.1.1](https://sdg-indikatoren.de/en/11-1-1/) assessment is contingent upon
the deep learning model employed.

For more context on the study, please read the final report of this study. This documentation instead focuses on outlining the repository structure and the instructions to reproduce our results.

## Repository Structure
This repository is based on the [repository](https://github.com/IDEAtlas/ai-dua-mapping) of the authors of the original study. However, during our investigation, we altered the legacy codebase, added new scripts and folders. The following elements were added and/or modified in comparison to the original repository:

- `/docs`: This folder consists of the pre-registration and the final report of this study. These documents provide details on the study design, outcomes and justifications.
- `/input`: all the external datasets which were used during our study
  - `/backup`: Datasets, whose computation takes longer. If the user does not want to compute this datasets from scratch, he can use these cached datasets to continue faster in the reproduction process.
  - `/processed`: Intermediate results from operations on raw input datasets
  - `/raw`: Raw (unmodified) input datasets, which were fetched from external sources
- `/scripts`: This folder contains all the scripts which were added by ourselves. These scripts feature different functionalities (e.g. computation of the reference dataset, statistical analysis, capturing of model performance metrics). Detailed descriptions on the functionality of each script are available on top of the scripts.
- `/figures`: The report contains figures, which were crafted programmatically and get stored in this folder. All figures are provided in the PNG-format.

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
You can either compute the reference dataset from scratch or use a pre-computed version, since the computation time can be high.
#### Option 4.1 Compute the reference dataset from scratch

```bash
cd scripts
python get_lima_reference.py
```
If you follow the instruction above, the resulting reference dataset will be automatically stored at the correct location for the next steps. See the [final report](docs/report.pdf) for the detailed methods.
#### Option 4.2 Use the pre-computed reference dataset
You find the pre-computed reference datset under `input/backup/lima_peru_reference_2025.geojson`. To continue, please copy this file to `data/raw/reference_data`.

### 5. Collect the samples

Each model is trained, evaluated and used for classification several times. One **run** consists of the three commands below, which share the same `--run` number. Replace `<MODEL>` by `mbcnn`, `fcndk6` or `unet`, and `<RUN>` by the run number (1, 2, 3, ...):

```bash
python main.py --task train     --city lima --country peru --year 2025 --model <MODEL> --run <RUN>
python main.py --task classify  --city lima --country peru --year 2025 --model <MODEL> --run <RUN> --weights ./checkpoint/lima_peru.s2.bd.<MODEL>.weights.h5
python main.py --task sdg_stats --city lima --country peru --year 2025 --model <MODEL> --run <RUN>
```

Repeat this for every model and every run. For example, with five runs per model, execute the three commands

- with `--model mbcnn` and `--run 1`, then `--run 2`, `--run 3`, `--run 4`, `--run 5`,
- then the same with `--model fcndk6`,
- then the same with `--model unet`.

For example, run 1 of the MB-CNN is:

```bash
python main.py --task train     --city lima --country peru --year 2025 --model mbcnn --run 1
python main.py --task classify  --city lima --country peru --year 2025 --model mbcnn --run 1 --weights ./checkpoint/lima_peru.s2.bd.mbcnn.weights.h5
python main.py --task sdg_stats --city lima --country peru --year 2025 --model mbcnn --run 1
```

and run 1 of the U-Net uses `--model unet --run 1` in the same commands.

The results of run *i* are stored at index *i − 1* of each list under the name of the model in `statistics.json` (created in the repository root). Please note:

- Execute the three commands of a run in this order and one after another, because each `train` overwrites the weights of that model and `classify` and `sdg_stats` must use the weights of the same run.
- Use the same `--run` number for all three commands of a run. Repeating a run number overwrites the previous values of that run.

### 6. Perform the statistical analysis of the samples
For the statistical analysis, first navigate into the `scripts` folder. Then, run the script responsible for the analysis.

```bash
cd scripts
python analyse_statistics.py
```

The result of the hypothesis test will be displayed in the console. Further, two figures (`/figures/efficiency.png` for the first hypothesis and `figures/sdg_indicators.png` for the second hypothesis) will be created and stored under the `figures` folder. These figures summarise the results for both hypotheses.

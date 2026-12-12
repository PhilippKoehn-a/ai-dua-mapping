#!/usr/bin/env python3
"""
Unified entry point for training, fine-tuning, classification and generate sdg stats workflows.
"""

import argparse
import logging
import os
import pathlib
import subprocess
import sys
from datetime import datetime

from tqdm import tqdm

from scripts.run_metrics import record_metric, timer
from utils.configs import load_configs

cfg = load_configs("config.yaml")

from utils.pipelines import Pipeline

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def parse_arguments():
    """Parse command-line arguments for all tasks."""
    parser = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    parser.add_argument(
        "--task",
        type=str,
        required=True,
        choices=["train", "finetune", "classify", "sdg_stats", "analysis"],
        help="Task to execute: train, finetune, classify, sdg_stats, analysis",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="mbcnn",
        choices=["mbcnn", "unet", "lightunet", "fcndk6", "fpn", "deeplab", "glavitu"],
        help="Model architecture (default: mbcnn)"
    )
    parser.add_argument("--city", type=str, required=True, help="City name (e.g., Salvador, Cape-Town)")
    parser.add_argument("--country", type=str, required=True, help="Country name (e.g., Brazil, South-Africa)")
    parser.add_argument("--year", type=int, required=True, help="Year for data collection (e.g., 2025)")
    parser.add_argument(
        "--weights",
        type=str,
        default=None,
        help="Path to initial weights file (optional, for finetune/classify tasks)"
    )
    parser.add_argument(
        "--run",
        type=int,
        default=1,
        help="1-based run index; metrics are stored at index run-1 in statistics.json (default: 1)",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=5,
        help="Determines the number of model runs during the analysis workflow. Defaults to 5.",
    )
    return parser.parse_args()


def normalize_city_name(city: str, country: str) -> str:
    """Normalize city and country names for file paths."""
    return f"{city}_{country}".lower().replace(" ", "_").replace("-", "_")


def run_workflow_train(city: str, country: str, year: int, city_normalized: str, model: str = "mbcnn", run: int = 1) -> int:
    """Run training workflow: prepare → train → test"""
    logger.info("TRAINING WORKFLOW START")
    logger.info(f"City: {city.capitalize()}, Country: {country.capitalize()}, Year: {year}, Model: {model.upper()}")
    
    # Step 1: Prepare data
    processed_dir = os.path.join(cfg.PROCESSED_DATA_PATH, city_normalized)
    if os.path.exists(processed_dir) and os.path.exists(os.path.join(processed_dir, "train")):
        logger.info("[1/3] Data preparation skipped. Processed data already exists. Delete the processed folder to start from scratch.")
    else:
        logger.info("[1/3] Preparing Data...")
        result = subprocess.run([
            sys.executable, "-m", "preprocessing.prepare_data",
            "--city", city,
            "--country", country,
            "--year", str(year),
            "--caller", "train"
        ], check=False)
        
        if result.returncode != 0:
            logger.error("[1/3] Preparing Data - FAILED!")
            return 1
    
    # Step 2: Train
    logger.info("[2/3] Training Model...")
    try:
        pipeline = Pipeline(stage="train", city=city_normalized, model=model)
        with timer() as t:  # new
            pipeline.run()
        record_metric(model, "runtimeTraining", t.seconds, run=run)
        logger.info(f"Training runtime: {t.seconds:.1f} s")  # new
    except Exception as e:
        logger.error(f"[2/3] Training Model - FAILED! {e}")
        return 1
    
    # Step 3: Test
    logger.info("[3/3] Evaluating Model...")
    try:
        pipeline = Pipeline(stage="test", city=city_normalized, model=model, run=run)   
        pipeline.run()
    except Exception as e:
        logger.error(f"[3/3] Evaluating Model - FAILED! {e}")
        return 1
    
    logger.info("TRAINING WORKFLOW COMPLETED")
    return 0


def run_workflow_finetune(city: str, country: str, year: int, city_normalized: str, weights: str = None, model: str = "mbcnn") -> int:
    """Run fine-tuning workflow: prepare → finetune"""
    logger.info("FINE-TUNING WORKFLOW START")
    logger.info(f"City: {city.capitalize()}, Country: {country.capitalize()}, Year: {year}, Model: {model.upper()}")
    if weights:
        logger.info(f"Using initial weights: {weights}")
    
    # Step 1: Prepare data
    processed_dir = os.path.join(cfg.PROCESSED_DATA_PATH, city_normalized)
    if os.path.exists(processed_dir) and os.path.exists(os.path.join(processed_dir, "train")):
        logger.info("[1/2] Data preparation skipped. Processed data already exists. Delete the processed folder to start from scratch.")
        result = subprocess.CompletedProcess(args=[], returncode=0)
    else:
        logger.info("[1/2] Preparing Data...")
        result = subprocess.run([
            sys.executable, "-m", "preprocessing.prepare_data",
            "--city", city,
            "--country", country,
            "--year", str(year),
            "--caller", "finetune"
        ], check=False)
    
    if result.returncode != 0:
        logger.error("[1/2] Preparing Data - FAILED!")
        return 1
    
    # Step 2: Fine-tune model
    logger.info("[2/2] Fine-tuning Model...")
    try:
        pipeline = Pipeline(stage="finetune", city=city_normalized, weight=weights, model=model)
        pipeline.run()
    except Exception as e:
        logger.error(f"[2/2] Fine-tuning Model - FAILED! {e}")
        return 1
    
    logger.info("FINE-TUNING WORKFLOW COMPLETED")
    return 0


def run_workflow_classify(city: str, country: str, year: int, city_normalized: str, weights: str = None, model: str = "mbcnn", run: int = 1) -> int:
    """Run classification workflow: prepare → infer"""
    logger.info("CLASSIFICATION WORKFLOW START")
    logger.info(f"City: {city.capitalize()}, Country: {country.capitalize()}, Year: {year}, Model: {model.upper()}")
    if weights:
        logger.info(f"Using model weights: {weights}")
    
    # Step 1: Prepare data
    logger.info("[1/2] Preparing Data...")
    result = subprocess.run([
        sys.executable, "-m", "preprocessing.prepare_data",
        "--city", city,
        "--country", country,
        "--year", str(year),
        "--caller", "classify"
    ], check=False)
    
    if result.returncode != 0:
        logger.error("[1/2] Preparing Data - FAILED!")
        return 1
    
    # Step 2: Run classification
    logger.info("[2/2] Running Classification...")
    s2_img = os.path.join(cfg.RAW_DATA_PATH, "sentinel", city_normalized, f"S2_{year}.tif")
    bd_path = os.path.join(cfg.RAW_DATA_PATH, "buildings/density", f"{city_normalized}_bd.tif")
    
    try:
        pipeline = Pipeline(stage="infer", city=city_normalized, s2=s2_img, bd=bd_path, weight=weights, model=model, run=run)
        with timer() as t:
            pipeline.run()
        record_metric(model, "runtimeClassification", t.seconds, run=run)  # new
        logger.info(f"Classification runtime: {t.seconds:.1f} s")  # new
    except Exception as e:
        logger.error(f"[2/2] Running Classification - FAILED! {e}")
        return 1
    logger.info("CLASSIFICATION WORKFLOW COMPLETED")
    return 0


def run_workflow_sdg_stats(city: str, country: str, year: int, city_normalized: str, model: str = "mbcnn", run: int = 1) -> int:
    """Run SDG statistics computation workflow."""
    logger.info("SDG STATISTICS WORKFLOW START")
    logger.info(f"City: {city.capitalize()}, Country: {country.capitalize()}, Year: {year}")
    
    # Step 1: Compute SDG statistics
    logger.info("[1/1] Computing SDG Statistics...")
    try:
        pipeline = Pipeline(stage="sdg_stats", city=city_normalized, model=model, year=year, run=run)
        pipeline.run()
    except Exception as e:
        logger.error(f"[1/1] Computing SDG Statistics - FAILED! {e}")
        return 1
    
    logger.info("SDG STATISTICS WORKFLOW COMPLETED")
    return 0


def run_analysis(iterations: int = 5) -> int:
    logger.info("ANALYSIS WORKFLOW START")
    models = ["mbcnn", "fcndk6", "unet"]
    city_normalised = normalize_city_name("lima", "peru")
    custom_weights_path = None
    for model in models:
        logger.info(f"Analysing {model}...")
        progress = tqdm(range(1, 3 * (iterations + 1)))
        for i in range(1, iterations + 1):
            result = run_workflow_train(
                "lima",
                "peru",
                2025,
                city_normalised,
                model,
                i,
            )
            if result:
                return result
            progress.update(1)
            # delete weight file after each iteration, since new training will start
            # and new weights should be used based on the prior training
            for weight_file in pathlib.Path("checkpoint").iterdir():
                if "lima" in weight_file.name:
                    custom_weights_path = weight_file
                    break
            assert isinstance(custom_weights_path, pathlib.Path)
            result = run_workflow_classify(
                "lima",
                "peru",
                2025,
                city_normalised,
                str(custom_weights_path),
                model,
                i,
            )
            if result:
                return result
            progress.update(1)
            custom_weights_path.unlink()
            result = run_workflow_sdg_stats(
                "lima",
                "peru",
                2025,
                city_normalised,
                model,
                i,
            )
            if result:
                return result
            custom_weights_path.unlink()
            progress.update(1)
    logger.info("ANALYSIS WORKFLOW COMPLETED")
    return 0


def main():
    """Main entry point."""
    args = parse_arguments()
    
    city_normalized = normalize_city_name(args.city, args.country)
    # Route to appropriate workflow
    if args.task == "train":
        return_code = run_workflow_train(args.city, args.country, args.year, city_normalized, args.model, args.run)
    elif args.task == "finetune":
        return_code = run_workflow_finetune(args.city, args.country, args.year, city_normalized, args.weights, args.model)
    elif args.task == "classify":
        return_code = run_workflow_classify(args.city, args.country, args.year, city_normalized, args.weights, args.model, args.run )
    elif args.task == "sdg_stats":
        return_code = run_workflow_sdg_stats(args.city, args.country, args.year, city_normalized, args.model, args.run)
    elif args.task == "analysis":
        return_code = run_analysis(args.iterations)
    else:
        logger.error(f"Unknown task: {args.task}")
        return_code = 1
    sys.exit(return_code)


if __name__ == "__main__":
    main()

"""
This script provides the metric-capturing logic. The defined functions are inserted into the legacy code
to store required information during model runtime.
"""

import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

# <repo root>/statistics.json  (this file lives in <repo root>/utils/)
STATS_PATH = Path(__file__).resolve().parents[1] / "statistics.json"
LIST_KEYS = (
    "precision",
    "recall",
    "runtimeClassification",
    "runtimeTraining",
    "sdg",
)


def _empty_entry():
    return {
        "precision": [],
        "recall": [],
        "runtimeClassification": [],
        "runtimeTraining": [],
        "sdg": [],
    }


def _load():
    if not STATS_PATH.exists():
        return {}
    text = STATS_PATH.read_text().strip()
    return json.loads(text) if text else {}


def _save(data):
    tmp = STATS_PATH.with_suffix(".json.tmp")
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, STATS_PATH)  # atomic write


def record_metric(model, key, value, run=1):
    """Store `value` for list metric `key` at index run-1 (1-based run number)."""
    if key not in LIST_KEYS:
        raise ValueError(f"Unknown metric '{key}', expected one of {LIST_KEYS}")
    if run < 1:
        raise ValueError("run must be >= 1")
    data = _load()
    entry = data.setdefault(model, _empty_entry())
    lst = entry.get(key)
    if not isinstance(lst, list):  # old file: null or a single number
        lst = [] if lst is None else [lst]
    entry[key] = lst
    lst.extend([None] * (run - len(lst)))  # pad so index run-1 exists
    lst[run - 1] = None if value is None else float(value)
    _save(data)


def dua_precision_recall(cm, dua_idx=2):
    """Precision and recall of the DUA class from a confusion matrix.

    Rows are true labels, columns predictions. Test labels: 0=NBA, 1=NDUA, 2=DUA.
    """
    if cm.shape[0] <= dua_idx:
        return 0.0, 0.0
    tp = float(cm[dua_idx, dua_idx])
    pred_total = float(cm[:, dua_idx].sum())
    true_total = float(cm[dua_idx, :].sum())
    precision = tp / pred_total if pred_total else 0.0
    recall = tp / true_total if true_total else 0.0
    return precision, recall


@contextmanager
def timer():
    """Usage: with timer() as t: ...; then t.seconds"""

    class _T:
        seconds = None

    t = _T()
    start = time.perf_counter()
    try:
        yield t
    finally:
        t.seconds = time.perf_counter() - start

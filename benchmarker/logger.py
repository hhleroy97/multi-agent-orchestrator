"""Appends BenchmarkResult to results.json (append-only). Organized by network type. Thread-safe."""

import json
import os
import threading
from dataclasses import asdict

from benchmarker.runner import BenchmarkResult

_lock = threading.Lock()
TOPOLOGY_KEYS = ("single", "star", "pipeline", "mesh")


def _results_path() -> str:
    return os.path.join(os.path.dirname(__file__), "results.json")


def _empty_by_topology() -> dict:
    return {k: [] for k in TOPOLOGY_KEYS}


def _load_raw(path: str) -> dict:
    """Load results file; migrate old array format to by-topology dict."""
    if not os.path.exists(path):
        return _empty_by_topology()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError, ValueError):
        # Recover gracefully from empty/corrupt files by reinitializing.
        return _empty_by_topology()
    if isinstance(data, list):
        # Migrate: group by topology
        by_topology = _empty_by_topology()
        for item in data:
            t = item.get("topology")
            if t in by_topology:
                by_topology[t].append(item)
        return by_topology
    # Ensure all topology keys exist
    for k in TOPOLOGY_KEYS:
        if k not in data:
            data[k] = []
    return data


def log_result(result: BenchmarkResult) -> None:
    """Append result under its topology key. Load/save is thread-safe."""
    with _lock:
        path = _results_path()
        data = _load_raw(path)
        key = result.topology
        if key not in data:
            data[key] = []
        data[key].append(asdict(result))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)


def load_results_by_topology() -> dict:
    """Return { topology: [run_dict, ...] } for API/dashboard. Thread-safe read."""
    with _lock:
        path = _results_path()
        return _load_raw(path)

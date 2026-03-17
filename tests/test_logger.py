"""Tests for result logging."""

import json
import os
import tempfile
from dataclasses import replace
from unittest.mock import patch

import pytest

from benchmarker.logger import log_result
from benchmarker.runner import BenchmarkResult


def test_log_result_appends_and_creates_file():
    result = BenchmarkResult(
        topology="mesh",
        output="out",
        input_tokens=1,
        output_tokens=1,
        latency_seconds=0.1,
        quality_score=5.0,
        quality_reasoning="r",
        timestamp="2025-01-01T00:00:00Z",
    )
    with tempfile.TemporaryDirectory() as d:
        with patch("benchmarker.logger._results_path", return_value=os.path.join(d, "results.json")):
            log_result(result)
            assert os.path.exists(os.path.join(d, "results.json"))
            with open(os.path.join(d, "results.json"), encoding="utf-8") as f:
                data = json.load(f)
            assert "mesh" in data
            assert len(data["mesh"]) == 1
            assert data["mesh"][0]["topology"] == "mesh"
            assert data["mesh"][0]["quality_score"] == 5.0

            log_result(replace(result, topology="single"))
            with open(os.path.join(d, "results.json"), encoding="utf-8") as f:
                data = json.load(f)
            assert "single" in data
            assert len(data["single"]) == 1
            assert data["single"][0]["topology"] == "single"


def test_log_result_recovers_from_empty_or_corrupt_file():
    result = BenchmarkResult(
        topology="single",
        output="out",
        input_tokens=2,
        output_tokens=3,
        latency_seconds=0.2,
        quality_score=6.0,
        quality_reasoning="r",
        timestamp="2025-01-01T00:00:00Z",
    )
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "results.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write("")  # invalid JSON; used to crash
        with patch("benchmarker.logger._results_path", return_value=path):
            log_result(result)
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            assert len(data["single"]) == 1

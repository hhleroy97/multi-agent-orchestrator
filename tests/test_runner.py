"""Tests for runner and BenchmarkResult."""

from dataclasses import asdict
from unittest.mock import MagicMock, patch

import pytest

from benchmarker.runner import BenchmarkResult, run_topology, run_topology_without_judge


def test_benchmark_result_dataclass():
    r = BenchmarkResult(
        topology="single",
        output="Some synthesis.",
        input_tokens=100,
        output_tokens=50,
        latency_seconds=1.5,
        quality_score=7.5,
        quality_reasoning="Good coverage.",
        timestamp="2025-01-01T12:00:00Z",
        run_id="run-123",
    )
    d = asdict(r)
    assert d["topology"] == "single"
    assert d["input_tokens"] == 100
    assert d["quality_score"] == 7.5
    assert d["run_id"] == "run-123"


@patch("benchmarker.runner.score", return_value=(7.0, "Mock reasoning"))
@patch("benchmarker.topologies.single.run", return_value=("Mock synthesis.", 100, 80))
def test_run_topology_single_returns_benchmark_result(mock_run, mock_score):
    client = MagicMock()
    params = {"max_tokens": 256}
    result = run_topology("single", client, topology_params=params)
    assert isinstance(result, BenchmarkResult)
    assert result.topology == "single"
    assert result.output == "Mock synthesis."
    assert result.input_tokens == 100
    assert result.output_tokens == 80
    assert result.quality_score == 7.0
    assert result.quality_reasoning == "Mock reasoning"
    assert isinstance(result.run_id, str)
    assert len(result.run_id) > 0
    assert result.topology_params == params
    assert result.latency_seconds >= 0
    assert "T" in result.timestamp and "Z" in result.timestamp or "+" in result.timestamp
    mock_run.assert_called()


@patch("benchmarker.topologies.single.run", return_value=("Mock synthesis.", 100, 80))
def test_run_topology_without_judge(mock_run):
    client = MagicMock()
    result = run_topology_without_judge("single", client)
    assert isinstance(result, BenchmarkResult)
    assert result.topology == "single"
    assert result.output == "Mock synthesis."
    assert result.input_tokens == 100
    assert result.output_tokens == 80
    assert result.quality_score == 0.0
    assert "Pending comparative judge" in result.quality_reasoning
    assert isinstance(result.run_id, str)
    assert len(result.run_id) > 0

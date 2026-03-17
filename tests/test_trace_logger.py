"""Tests for trace logging and lifecycle."""

import os
import tempfile
from unittest.mock import patch

from benchmarker.trace_logger import (
    append_trace_event,
    complete_trace,
    load_traces_by_topology,
    start_trace,
)


def test_trace_lifecycle_records_events_and_final_output():
    with tempfile.TemporaryDirectory() as d:
        traces_path = os.path.join(d, "traces.json")
        with patch("benchmarker.trace_logger._traces_path", return_value=traces_path):
            start_trace("run-1", "single", "task prompt")
            append_trace_event(
                "run-1",
                "single",
                {
                    "kind": "agent_output",
                    "agent": "single_agent",
                    "stage": "synthesis",
                    "content": "partial output",
                },
            )
            complete_trace("run-1", "single", "final synthesis", status="completed")

            traces = load_traces_by_topology()
            assert "single" in traces
            assert len(traces["single"]) == 1
            run = traces["single"][0]
            assert run["run_id"] == "run-1"
            assert run["status"] == "completed"
            assert run["final_output"] == "final synthesis"
            assert len(run["events"]) == 1
            assert run["events"][0]["agent"] == "single_agent"


def test_trace_logger_recovers_from_corrupt_file():
    with tempfile.TemporaryDirectory() as d:
        traces_path = os.path.join(d, "traces.json")
        with open(traces_path, "w", encoding="utf-8") as f:
            f.write("not-json")
        with patch("benchmarker.trace_logger._traces_path", return_value=traces_path):
            start_trace("run-x", "mesh", "task")
            append_trace_event(
                "run-x",
                "mesh",
                {
                    "kind": "agent_output",
                    "agent": "agent_1",
                    "stage": "round_1",
                    "content": "hello",
                },
            )
            traces = load_traces_by_topology()
            assert len(traces["mesh"]) == 1
            assert traces["mesh"][0]["run_id"] == "run-x"

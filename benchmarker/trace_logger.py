"""Trace logging for topology runs (agent interactions + final output)."""

import json
import os
import threading
from datetime import datetime, timezone
from typing import Any

TOPOLOGY_KEYS = ("single", "star", "pipeline", "mesh")
_lock = threading.Lock()


def _traces_path() -> str:
    return os.path.join(os.path.dirname(__file__), "traces.json")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _empty_traces() -> dict[str, list[dict[str, Any]]]:
    return {k: [] for k in TOPOLOGY_KEYS}


def _load_raw(path: str) -> dict[str, list[dict[str, Any]]]:
    if not os.path.exists(path):
        return _empty_traces()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError, ValueError):
        return _empty_traces()
    if not isinstance(data, dict):
        return _empty_traces()
    for key in TOPOLOGY_KEYS:
        if key not in data or not isinstance(data[key], list):
            data[key] = []
    return data


def _find_run(traces: dict[str, list[dict[str, Any]]], topology: str, run_id: str) -> dict[str, Any] | None:
    for run in traces.get(topology, []):
        if run.get("run_id") == run_id:
            return run
    return None


def start_trace(run_id: str, topology: str, task_prompt: str) -> None:
    """Create a new in-progress trace record for a topology run."""
    with _lock:
        path = _traces_path()
        traces = _load_raw(path)
        if _find_run(traces, topology, run_id) is None:
            traces.setdefault(topology, []).append(
                {
                    "run_id": run_id,
                    "topology": topology,
                    "task_prompt": task_prompt,
                    "status": "running",
                    "started_at": _now_iso(),
                    "completed_at": None,
                    "final_output": "",
                    "error": None,
                    "events": [],
                }
            )
        with open(path, "w", encoding="utf-8") as f:
            json.dump(traces, f, indent=2, ensure_ascii=False)


def append_trace_event(run_id: str, topology: str, event: dict[str, Any]) -> None:
    """Append one interaction event to a trace."""
    with _lock:
        path = _traces_path()
        traces = _load_raw(path)
        run = _find_run(traces, topology, run_id)
        if run is None:
            traces.setdefault(topology, []).append(
                {
                    "run_id": run_id,
                    "topology": topology,
                    "task_prompt": "",
                    "status": "running",
                    "started_at": _now_iso(),
                    "completed_at": None,
                    "final_output": "",
                    "error": None,
                    "events": [],
                }
            )
            run = _find_run(traces, topology, run_id)
        if run is None:
            return

        events = run.setdefault("events", [])
        payload = dict(event)
        payload.setdefault("timestamp", _now_iso())
        payload.setdefault("seq", len(events) + 1)
        events.append(payload)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(traces, f, indent=2, ensure_ascii=False)


def complete_trace(
    run_id: str,
    topology: str,
    final_output: str,
    *,
    status: str = "completed",
    error: str | None = None,
) -> None:
    """Mark a trace finished and store final output."""
    with _lock:
        path = _traces_path()
        traces = _load_raw(path)
        run = _find_run(traces, topology, run_id)
        if run is None:
            traces.setdefault(topology, []).append(
                {
                    "run_id": run_id,
                    "topology": topology,
                    "task_prompt": "",
                    "status": status,
                    "started_at": _now_iso(),
                    "completed_at": _now_iso(),
                    "final_output": final_output,
                    "error": error,
                    "events": [],
                }
            )
        else:
            run["status"] = status
            run["completed_at"] = _now_iso()
            run["final_output"] = final_output
            run["error"] = error

        with open(path, "w", encoding="utf-8") as f:
            json.dump(traces, f, indent=2, ensure_ascii=False)


def load_traces_by_topology() -> dict[str, list[dict[str, Any]]]:
    with _lock:
        return _load_raw(_traces_path())

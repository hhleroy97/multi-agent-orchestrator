"""Runs a topology by name and returns a BenchmarkResult."""

import importlib
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

import anthropic

from benchmarker.judge import score
from benchmarker.task import SOURCE_DOCS, SYNTHESIS_RUBRIC, TASK_PROMPT
from benchmarker.trace_logger import append_trace_event, complete_trace, start_trace


def _get_topology_run(name: str):
    """Resolve topology module from package or from local topologies/ (when run as script)."""
    try:
        mod = importlib.import_module(f"benchmarker.topologies.{name}")
    except ModuleNotFoundError:
        mod = importlib.import_module(f"topologies.{name}")
    return getattr(mod, "run")


@dataclass
class BenchmarkResult:
    topology: str
    output: str
    input_tokens: int
    output_tokens: int
    latency_seconds: float
    quality_score: float
    quality_reasoning: str
    timestamp: str
    run_id: str = ""
    topology_params: dict[str, Any] | None = None


def run_topology(
    name: str, client: anthropic.Anthropic, topology_params: dict[str, Any] | None = None
) -> BenchmarkResult:
    """Run the named topology, time it, accumulate tokens, judge the output; return BenchmarkResult."""
    run_fn = _get_topology_run(name)
    run_id = str(uuid.uuid4())
    start_trace(run_id, name, TASK_PROMPT)

    start = time.perf_counter()
    output = ""
    try:
        def on_event(payload: dict[str, Any]) -> None:
            append_trace_event(run_id, name, payload)

        output, input_tokens, output_tokens = _run_with_optional_trace_callback(
            run_fn, TASK_PROMPT, SOURCE_DOCS, client, on_event, topology_params
        )
        latency_seconds = time.perf_counter() - start

        quality_score, quality_reasoning = score(
            output, SOURCE_DOCS, SYNTHESIS_RUBRIC, client
        )
        append_trace_event(
            run_id,
            name,
            {
                "kind": "judge_score",
                "agent": "judge",
                "stage": "final_score",
                "content": quality_reasoning,
                "quality_score": quality_score,
            },
        )
        complete_trace(run_id, name, output, status="completed")
    except Exception as exc:
        complete_trace(run_id, name, output, status="failed", error=str(exc))
        raise

    return BenchmarkResult(
        topology=name,
        run_id=run_id,
        output=output,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_seconds=round(latency_seconds, 2),
        quality_score=quality_score,
        quality_reasoning=quality_reasoning,
        timestamp=datetime.now(timezone.utc).isoformat(),
        topology_params=topology_params or None,
    )


def run_topology_without_judge(
    name: str, client: anthropic.Anthropic, topology_params: dict[str, Any] | None = None
) -> BenchmarkResult:
    """Run named topology and collect output/tokens/latency without quality scoring."""
    run_fn = _get_topology_run(name)
    run_id = str(uuid.uuid4())
    start_trace(run_id, name, TASK_PROMPT)

    start = time.perf_counter()
    output = ""
    try:
        def on_event(payload: dict[str, Any]) -> None:
            append_trace_event(run_id, name, payload)

        output, input_tokens, output_tokens = _run_with_optional_trace_callback(
            run_fn, TASK_PROMPT, SOURCE_DOCS, client, on_event, topology_params
        )
        latency_seconds = time.perf_counter() - start
        complete_trace(run_id, name, output, status="completed")
    except Exception as exc:
        complete_trace(run_id, name, output, status="failed", error=str(exc))
        raise

    return BenchmarkResult(
        topology=name,
        run_id=run_id,
        output=output,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_seconds=round(latency_seconds, 2),
        quality_score=0.0,
        quality_reasoning="Pending comparative judge.",
        timestamp=datetime.now(timezone.utc).isoformat(),
        topology_params=topology_params or None,
    )


def _run_with_optional_trace_callback(
    run_fn: Callable[..., tuple[str, int, int]],
    task_prompt: str,
    source_docs: list[str],
    client: anthropic.Anthropic,
    on_event: Callable[[dict[str, Any]], None],
    topology_params: dict[str, Any] | None = None,
) -> tuple[str, int, int]:
    try:
        return run_fn(
            task_prompt,
            source_docs,
            client,
            on_event=on_event,
            topology_params=topology_params,
        )
    except TypeError:
        try:
            return run_fn(task_prompt, source_docs, client, on_event=on_event)
        except TypeError:
            try:
                return run_fn(
                    task_prompt,
                    source_docs,
                    client,
                    topology_params=topology_params,
                )
            except TypeError:
                return run_fn(task_prompt, source_docs, client)

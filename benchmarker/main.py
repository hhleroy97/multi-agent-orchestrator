"""CLI entrypoint: run a topology by name or all topologies."""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

# Support running as script from benchmarker/ or as module from project root
if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import anthropic
from dotenv import load_dotenv

from benchmarker.judge import score_relative
from benchmarker.logger import log_result
from benchmarker.runner import BenchmarkResult, run_topology, run_topology_without_judge
from benchmarker.task import SOURCE_DOCS, SYNTHESIS_RUBRIC

# Load .env from project root (parent of benchmarker/)
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_project_root, ".env"))


def _ensure_api_key() -> anthropic.Anthropic:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        print("Error: ANTHROPIC_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)
    return anthropic.Anthropic()


def _print_table(results: list[BenchmarkResult]) -> None:
    """Print a simple comparison table."""
    headers = ("Topology", "Quality", "Input Tok", "Output Tok", "Latency")
    rows = [
        (
            r.topology,
            str(round(r.quality_score, 1)),
            str(r.input_tokens),
            str(r.output_tokens),
            f"{r.latency_seconds}s",
        )
        for r in results
    ]
    col_widths = [max(len(str(h)), max(len(str(r[i])) for r in rows) + 1) for i, h in enumerate(headers)]
    col_widths[0] = max(col_widths[0], 10)
    fmt = "  ".join(f"{{:<{w}}}" for w in col_widths)
    print(fmt.format(*headers))
    print("-" * (sum(col_widths) + 2 * (len(col_widths) - 1)))
    for row in rows:
        print(fmt.format(*row))


def _run_one(name: str, client: anthropic.Anthropic) -> BenchmarkResult:
    """Run a single topology; used by executor."""
    return run_topology_without_judge(name, client)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run agent topology benchmarks.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--topology", choices=["single", "star", "pipeline", "mesh"], help="Run a single topology")
    group.add_argument("--all", action="store_true", help="Run all 4 topologies concurrently and print comparison table")
    parser.add_argument(
        "--json-lines",
        action="store_true",
        help="With --all: print one JSON object per completed topology to stdout for dashboard consumption",
    )
    args = parser.parse_args()

    client = _ensure_api_key()
    results: list[BenchmarkResult] = []

    if args.all:
        topology_names = ["single", "star", "pipeline", "mesh"]
        print(f"Running {len(topology_names)} topologies concurrently...", flush=True)
        with ThreadPoolExecutor(max_workers=4) as executor:
            future_to_name = {executor.submit(_run_one, name, client): name for name in topology_names}
            for future in as_completed(future_to_name):
                name = future_to_name[future]
                try:
                    result = future.result()
                    results.append(result)
                    # Real-time update: one line per completed topology run
                    print(
                        f"  Completed: {result.topology}  "
                        f"in={result.input_tokens} out={result.output_tokens}  latency={result.latency_seconds}s",
                        flush=True,
                    )
                    if args.json_lines:
                        payload = {
                            "topology": result.topology,
                            "run_id": result.run_id,
                            "status": "completed_unscored",
                            "input_tokens": result.input_tokens,
                            "output_tokens": result.output_tokens,
                            "latency_seconds": result.latency_seconds,
                            "timestamp": result.timestamp,
                        }
                        print(json.dumps(payload), flush=True)
                except Exception as e:
                    print(f"  Failed {name}: {e}", file=sys.stderr, flush=True)

        # Comparative scoring in one judge call across all completed topology outputs.
        if results:
            outputs = {r.topology: r.output for r in results}
            comparative = score_relative(outputs, SOURCE_DOCS, SYNTHESIS_RUBRIC, client)
            for r in results:
                if r.topology in comparative:
                    r.quality_score, r.quality_reasoning = comparative[r.topology]
                log_result(r)
                print(
                    f"  Scored: {r.topology}  quality={r.quality_score:.1f}",
                    flush=True,
                )
                if args.json_lines:
                    payload = {
                        "topology": r.topology,
                            "run_id": r.run_id,
                        "status": "scored",
                        "quality_score": r.quality_score,
                        "timestamp": r.timestamp,
                    }
                    print(json.dumps(payload), flush=True)
        # Sort by topology name so table order is stable
        results.sort(key=lambda r: r.topology)
        print()
        _print_table(results)
    else:
        result = run_topology(args.topology, client)
        log_result(result)
        results.append(result)
        _print_table(results)


if __name__ == "__main__":
    main()

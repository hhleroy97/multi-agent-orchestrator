"""Flask server: serves /api/results (by topology) and dashboard static files."""

import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict

# Ensure project root is on path when running as script or module
_benchmarker_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_benchmarker_dir)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import anthropic
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from benchmarker.judge import score_relative
from benchmarker.logger import load_results_by_topology
from benchmarker.logger import log_result
from benchmarker.runner import BenchmarkResult, run_topology, run_topology_without_judge
from benchmarker.task import SOURCE_DOCS, SYNTHESIS_RUBRIC
from benchmarker.trace_logger import load_traces_by_topology

app = Flask(__name__, static_folder=None)
CORS(app, origins=["http://localhost:5173", "http://127.0.0.1:5173"])

# Dashboard build lives in project_root/dashboard/dist
DASHBOARD_DIST = os.path.join(_project_root, "dashboard", "dist")
TOPOLOGIES = ("single", "star", "pipeline", "mesh")

# Load .env from project root.
load_dotenv(os.path.join(_project_root, ".env"))


@app.route("/api/results", methods=["GET"])
def api_results():
    """Return results grouped by topology: { single: [...], star: [...], ... }."""
    data = load_results_by_topology()
    return jsonify(data)


@app.route("/api/traces", methods=["GET"])
def api_traces():
    """Return run traces grouped by topology for playback/realtime dashboard."""
    data = load_traces_by_topology()
    return jsonify(data)


@app.route("/api/run", methods=["POST"])
def api_run():
    """Run one or all topologies from dashboard controls and log results."""
    payload = request.get_json(silent=True) or {}
    topology = payload.get("topology")
    run_with_judge = bool(payload.get("judge", True))
    raw_params = payload.get("params")
    topology_params = raw_params if isinstance(raw_params, dict) else {}

    if topology not in TOPOLOGIES and topology != "all":
        return jsonify({"error": "Invalid topology. Expected one of single/star/pipeline/mesh/all."}), 400

    try:
        client = _ensure_api_key()
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 400

    if topology == "all":
        results = _run_all_topologies(client, topology_params)
        for result in results:
            log_result(result)
        return jsonify({"status": "completed", "results": [asdict(r) for r in results]})

    result = (
        run_topology(topology, client, topology_params=topology_params)
        if run_with_judge
        else run_topology_without_judge(topology, client, topology_params=topology_params)
    )
    log_result(result)
    return jsonify({"status": "completed", "result": asdict(result)})


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_dashboard(path: str):
    """Serve the React dashboard; index.html for all non-file routes."""
    if path and os.path.exists(os.path.join(DASHBOARD_DIST, path)):
        return send_from_directory(DASHBOARD_DIST, path)
    if not os.path.exists(os.path.join(DASHBOARD_DIST, "index.html")):
        return (
            "Dashboard not built. Run: cd dashboard && npm run build",
            404,
        )
    return send_from_directory(DASHBOARD_DIST, "index.html")


def main() -> None:
    app.run(host="127.0.0.1", port=5000, debug=True)


def _ensure_api_key() -> anthropic.Anthropic:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY environment variable is not set.")
    return anthropic.Anthropic()


def _run_all_topologies(
    client: anthropic.Anthropic, topology_params: dict[str, dict]
) -> list[BenchmarkResult]:
    results: list[BenchmarkResult] = []

    with ThreadPoolExecutor(max_workers=4) as executor:
        future_to_name = {
            executor.submit(
                run_topology_without_judge,
                topology,
                client,
                topology_params=topology_params.get(topology, {}),
            ): topology
            for topology in TOPOLOGIES
        }
        for future in as_completed(future_to_name):
            results.append(future.result())

    outputs = {r.topology: r.output for r in results}
    comparative = score_relative(outputs, SOURCE_DOCS, SYNTHESIS_RUBRIC, client)
    for result in results:
        if result.topology in comparative:
            score_value, score_reasoning = comparative[result.topology]
            result.quality_score = score_value
            result.quality_reasoning = score_reasoning

    results.sort(key=lambda r: r.topology)
    return results


if __name__ == "__main__":
    main()

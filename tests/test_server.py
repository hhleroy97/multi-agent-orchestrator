"""Tests for server run endpoints."""

from unittest.mock import MagicMock, patch

from benchmarker.runner import BenchmarkResult
from benchmarker.server import app


def _result(topology: str) -> BenchmarkResult:
    return BenchmarkResult(
        topology=topology,
        output=f"{topology} output",
        input_tokens=100,
        output_tokens=80,
        latency_seconds=1.2,
        quality_score=8.1,
        quality_reasoning="ok",
        timestamp="2026-03-17T00:00:00Z",
        run_id=f"run-{topology}",
        topology_params={"max_tokens": 256},
    )


def test_api_run_single_topology():
    client = app.test_client()
    with (
        patch("benchmarker.server._ensure_api_key", return_value=MagicMock()),
        patch("benchmarker.server.run_topology", return_value=_result("single")) as mock_run,
        patch("benchmarker.server.log_result"),
    ):
        response = client.post(
            "/api/run",
            json={
                "topology": "single",
                "judge": True,
                "params": {"max_tokens": 256},
            },
        )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "completed"
    assert payload["result"]["topology"] == "single"
    mock_run.assert_called_once()


def test_api_run_all_topologies():
    client = app.test_client()
    with (
        patch("benchmarker.server._ensure_api_key", return_value=MagicMock()),
        patch(
            "benchmarker.server._run_all_topologies",
            return_value=[_result("single"), _result("mesh")],
        ),
        patch("benchmarker.server.log_result"),
    ):
        response = client.post(
            "/api/run",
            json={
                "topology": "all",
                "params": {"single": {"max_tokens": 256}},
            },
        )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "completed"
    assert len(payload["results"]) == 2


def test_api_run_rejects_invalid_topology():
    client = app.test_client()
    response = client.post("/api/run", json={"topology": "unknown"})
    assert response.status_code == 400
    payload = response.get_json()
    assert "Invalid topology" in payload["error"]

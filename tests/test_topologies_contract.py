"""Tests that each topology's run() conforms to the contract (with mocked client)."""

from unittest.mock import MagicMock

import pytest

from benchmarker.task import SOURCE_DOCS, TASK_PROMPT
from benchmarker.topologies import single, star, pipeline, mesh


def _mock_client_with_usage(in_tok=100, out_tok=50, text="Synthesis."):
    client = MagicMock()
    resp = MagicMock()
    resp.content = [MagicMock()]
    resp.content[0].text = text
    resp.usage.input_tokens = in_tok
    resp.usage.output_tokens = out_tok
    client.messages.create.return_value = resp
    return client


def test_single_returns_tuple_and_accumulates_tokens():
    client = _mock_client_with_usage(200, 100, "Single synthesis.")
    out, inp, out_tok = single.run(TASK_PROMPT, SOURCE_DOCS, client)
    assert out == "Single synthesis."
    assert inp == 200
    assert out_tok == 100
    client.messages.create.assert_called_once()


def test_pipeline_returns_tuple_and_three_calls():
    r1 = MagicMock()
    r1.content = [MagicMock()]
    r1.content[0].text = "Draft"
    r1.usage.input_tokens = 500
    r1.usage.output_tokens = 200
    r2 = MagicMock()
    r2.content = [MagicMock()]
    r2.content[0].text = "Critique"
    r2.usage.input_tokens = 300
    r2.usage.output_tokens = 100
    r3 = MagicMock()
    r3.content = [MagicMock()]
    r3.content[0].text = "Final synthesis."
    r3.usage.input_tokens = 400
    r3.usage.output_tokens = 250
    client = MagicMock()
    client.messages.create.side_effect = [r1, r2, r3]

    out, inp, out_tok = pipeline.run(TASK_PROMPT, SOURCE_DOCS, client)
    assert out == "Final synthesis."
    assert inp == 500 + 300 + 400
    assert out_tok == 200 + 100 + 250
    assert client.messages.create.call_count == 3


def test_star_returns_tuple():
    # Orchestrator returns JSON plan; workers return text; final returns synthesis
    client = MagicMock()
    plan_resp = MagicMock()
    plan_resp.content = [MagicMock()]
    plan_resp.content[0].text = '{"worker_1": "Summ doc 1", "worker_2": "Summ doc 2", "worker_3": "Summ doc 3"}'
    plan_resp.usage.input_tokens = 400
    plan_resp.usage.output_tokens = 80
    worker_resp = MagicMock()
    worker_resp.content = [MagicMock()]
    worker_resp.content[0].text = "Worker output"
    worker_resp.usage.input_tokens = 200
    worker_resp.usage.output_tokens = 60
    final_resp = MagicMock()
    final_resp.content = [MagicMock()]
    final_resp.content[0].text = "Star synthesis."
    final_resp.usage.input_tokens = 600
    final_resp.usage.output_tokens = 300
    client.messages.create.side_effect = [plan_resp, worker_resp, worker_resp, worker_resp, final_resp]

    out, inp, out_tok = star.run(TASK_PROMPT, SOURCE_DOCS, client)
    assert out == "Star synthesis."
    assert inp == 400 + 200 * 3 + 600
    assert out_tok == 80 + 60 * 3 + 300


def test_mesh_returns_tuple():
    # 3 initial + 3 round-2 + 1 aggregator = 7 calls
    client = MagicMock()
    agent_resp = MagicMock()
    agent_resp.content = [MagicMock()]
    agent_resp.content[0].text = "Take"
    agent_resp.usage.input_tokens = 300
    agent_resp.usage.output_tokens = 100
    agg_resp = MagicMock()
    agg_resp.content = [MagicMock()]
    agg_resp.content[0].text = "Mesh synthesis."
    agg_resp.usage.input_tokens = 500
    agg_resp.usage.output_tokens = 350
    client.messages.create.side_effect = [agent_resp] * 6 + [agg_resp]

    out, inp, out_tok = mesh.run(TASK_PROMPT, SOURCE_DOCS, client)
    assert out == "Mesh synthesis."
    assert inp == 300 * 6 + 500
    assert out_tok == 100 * 6 + 350
    assert client.messages.create.call_count == 7

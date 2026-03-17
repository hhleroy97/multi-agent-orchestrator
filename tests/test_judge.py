"""Tests for judge scoring (with mocked API)."""

import json
from unittest.mock import MagicMock

import pytest

from benchmarker.judge import score, score_relative


def test_score_returns_tuple_and_parses_json():
    mock_response = MagicMock()
    mock_response.content = [MagicMock()]
    mock_response.content[0].text = json.dumps({
        "score": 8.5,
        "reasoning": "Strong coverage of contradictions.",
    })

    client = MagicMock()
    client.messages.create.return_value = mock_response

    out, docs, rubric = "A synthesis.", ["doc1", "doc2"], "Score 0-10."
    s, r = score(out, docs, rubric, client)
    assert s == 8.5
    assert "contradictions" in r or "Strong" in r


def test_score_handles_markdown_code_block():
    mock_response = MagicMock()
    mock_response.content = [MagicMock()]
    mock_response.content[0].text = '```json\n{"score": 6.0, "reasoning": "OK."}\n```'

    client = MagicMock()
    client.messages.create.return_value = mock_response

    s, r = score("x", ["a"], "rubric", client)
    assert s == 6.0
    assert "OK" in r


def test_score_fallback_on_parse_error():
    mock_response = MagicMock()
    mock_response.content = [MagicMock()]
    mock_response.content[0].text = "I give it a 7 out of 10. Good job."

    client = MagicMock()
    client.messages.create.return_value = mock_response

    s, r = score("x", ["a"], "rubric", client)
    assert s == 7.0


def test_score_parses_dimension_schema_and_recomputes_total():
    mock_response = MagicMock()
    mock_response.content = [MagicMock()]
    mock_response.content[0].text = json.dumps(
        {
            "dimensions": {
                "accuracy": 2.8,
                "contradictions": 2.4,
                "integration_coherence": 1.6,
                "concision": 2.0,
            },
            "reasoning": {
                "accuracy": "Mostly faithful.",
                "contradictions": "Clear tension coverage.",
                "integration_coherence": "Integrated structure.",
                "concision": "Slightly verbose.",
            },
            "overall_reasoning": "Solid synthesis overall.",
        }
    )

    client = MagicMock()
    client.messages.create.return_value = mock_response

    # Very short output => deterministic concision band should force concision to 0.0
    s, r = score("too short", ["a"], "rubric", client)
    # 2.8 + 2.4 + 1.6 + 0.0 = 6.8
    assert s == 6.8
    assert "Concision" in r


def test_score_relative_returns_per_topology_scores():
    mock_response = MagicMock()
    mock_response.content = [MagicMock()]
    mock_response.content[0].text = json.dumps(
        {
            "results": {
                "single": {
                    "dimensions": {
                        "accuracy": 2.0,
                        "contradictions": 1.8,
                        "integration_coherence": 1.4,
                        "concision": 2.0,
                    },
                    "reasoning": {
                        "accuracy": "ok",
                        "contradictions": "ok",
                        "integration_coherence": "ok",
                        "concision": "ok",
                    },
                    "overall_reasoning": "single overall",
                    "rank": 2,
                },
                "star": {
                    "dimensions": {
                        "accuracy": 2.4,
                        "contradictions": 2.2,
                        "integration_coherence": 1.8,
                        "concision": 2.0,
                    },
                    "reasoning": {
                        "accuracy": "better",
                        "contradictions": "better",
                        "integration_coherence": "better",
                        "concision": "better",
                    },
                    "overall_reasoning": "star overall",
                    "rank": 1,
                },
            }
        }
    )

    client = MagicMock()
    client.messages.create.return_value = mock_response
    outputs = {"single": "word " * 420, "star": "word " * 420}
    scored = score_relative(outputs, ["doc1", "doc2", "doc3"], "rubric", client)

    assert "single" in scored and "star" in scored
    assert scored["star"][0] >= scored["single"][0]
    assert "Accuracy" in scored["single"][1]

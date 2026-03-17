"""Tests for task definition and source documents."""

import pytest

from benchmarker.task import SOURCE_DOCS, SYNTHESIS_RUBRIC, TASK_PROMPT


def test_task_prompt_mentions_synthesis_and_word_count():
    assert "synthesis" in TASK_PROMPT.lower()
    assert "400" in TASK_PROMPT and "500" in TASK_PROMPT
    assert "agreement" in TASK_PROMPT.lower() or "agree" in TASK_PROMPT.lower()
    assert "contradiction" in TASK_PROMPT.lower()


def test_source_docs_count():
    assert len(SOURCE_DOCS) == 3


def test_source_docs_length_roughly_150_words():
    for i, doc in enumerate(SOURCE_DOCS):
        words = len(doc.split())
        assert 100 <= words <= 250, f"Doc {i+1} has {words} words (target ~150)"


def test_rubric_has_scoring_dimensions():
    r = SYNTHESIS_RUBRIC.lower()
    assert "0" in r and "10" in r
    assert "accuracy" in r or "correct" in r
    assert "contradiction" in r or "tension" in r
    assert "coherence" in r or "structure" in r
    assert "concision" in r or "concis" in r

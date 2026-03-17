"""LLM-as-judge: scores synthesis output against a rubric."""

import json
import re
import anthropic

MODEL = "claude-sonnet-4-20250514"

JUDGE_SYSTEM = """You are a strict evaluator. You score synthesis documents against a rubric.
Return JSON only (no markdown, no prose outside JSON).
Use this schema exactly:
{
  "dimensions": {
    "accuracy": <float>,
    "contradictions": <float>,
    "integration_coherence": <float>,
    "concision": <float>
  },
  "reasoning": {
    "accuracy": "<short reason>",
    "contradictions": "<short reason>",
    "integration_coherence": "<short reason>",
    "concision": "<short reason>"
  },
  "overall_reasoning": "<1-3 sentences>"
}
"""


def _extract_json(text: str) -> str:
    """Return likely JSON payload, tolerating accidental code fences."""
    raw = text.strip()
    if "```" in raw:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
        if match:
            return match.group(1).strip()
    return raw


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def _concision_from_word_count(text: str) -> float:
    """Deterministic base concision score from rubric length bands."""
    wc = _word_count(text)
    if 400 <= wc <= 500:
        return 2.0
    if 350 <= wc <= 399 or 501 <= wc <= 550:
        return 1.0
    if 300 <= wc <= 349 or 551 <= wc <= 650:
        return 0.5
    return 0.0


def _build_reasoning(
    dims: dict[str, float], reasoning_obj: dict[str, str], word_count: int
) -> str:
    parts = [
        f"Accuracy ({dims['accuracy']:.1f}/3.0): {reasoning_obj.get('accuracy', 'N/A')}",
        f"Contradictions ({dims['contradictions']:.1f}/3.0): {reasoning_obj.get('contradictions', 'N/A')}",
        f"Integration & coherence ({dims['integration_coherence']:.1f}/2.0): {reasoning_obj.get('integration_coherence', 'N/A')}",
        f"Concision ({dims['concision']:.1f}/2.0, words={word_count}): {reasoning_obj.get('concision', 'N/A')}",
    ]
    return "\n".join(parts)


def _compute_total_with_caps(dims: dict[str, float]) -> float:
    total = (
        dims["accuracy"]
        + dims["contradictions"]
        + dims["integration_coherence"]
        + dims["concision"]
    )
    if dims["contradictions"] <= 1.0:
        total = min(total, 6.0)
    if dims["accuracy"] <= 1.0:
        total = min(total, 5.0)
    return round(_clamp(total, 0.0, 10.0), 1)


def _normalize_dims(raw_dims: dict, output_text: str) -> dict[str, float]:
    """Normalize and clamp rubric dimensions; enforce deterministic concision band."""
    return {
        "accuracy": _clamp(float(raw_dims.get("accuracy", 0.0)), 0.0, 3.0),
        "contradictions": _clamp(float(raw_dims.get("contradictions", 0.0)), 0.0, 3.0),
        "integration_coherence": _clamp(
            float(raw_dims.get("integration_coherence", 0.0)), 0.0, 2.0
        ),
        "concision": min(
            _clamp(float(raw_dims.get("concision", 0.0)), 0.0, 2.0),
            _concision_from_word_count(output_text),
        ),
    }


def score(
    output: str,
    source_docs: list[str],
    rubric: str,
    client: anthropic.Anthropic,
) -> tuple[float, str]:
    """Score the synthesis 0-10 against the rubric; return (score, reasoning)."""
    docs_text = "\n\n---\n\n".join(
        f"Document {i + 1}:\n{doc}" for i, doc in enumerate(source_docs)
    )
    user_message = f"""Score the following synthesis from 0 to 10 using this rubric:

{rubric}

---

Source documents (for reference):
{docs_text}

---

Synthesis to score:
{output}

Important:
- Use the full rubric ranges.
- Be strict on contradictions and word-count compliance.
- Return JSON only with the exact schema in the system prompt.
"""

    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=JUDGE_SYSTEM,
        messages=[{"role": "user", "content": user_message}],
    )
    text = _extract_json(response.content[0].text)
    wc = _word_count(output)

    try:
        data = json.loads(text)

        # Backward compatibility with old judge format.
        if "score" in data and "dimensions" not in data:
            return (_clamp(float(data["score"]), 0.0, 10.0), data.get("reasoning", ""))

        dims = _normalize_dims(data["dimensions"], output)
        total = _compute_total_with_caps(dims)

        reasoning_obj = data.get("reasoning", {})
        reasoning = _build_reasoning(dims, reasoning_obj, wc)
        overall = data.get("overall_reasoning")
        if overall:
            reasoning = f"{reasoning}\n\nOverall: {overall}"
        return (total, reasoning)
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        # Fallback: try to extract a number from free text.
        num_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:/|out of)?\s*10", text)
        if num_match:
            return (_clamp(float(num_match.group(1)), 0.0, 10.0), text[:500])
        return (0.0, f"Parse error: {e}. Raw: {text[:300]}")


def score_relative(
    outputs_by_topology: dict[str, str],
    source_docs: list[str],
    rubric: str,
    client: anthropic.Anthropic,
) -> dict[str, tuple[float, str]]:
    """Comparative judge in one call: score all topology outputs side-by-side."""
    docs_text = "\n\n---\n\n".join(
        f"Document {i + 1}:\n{doc}" for i, doc in enumerate(source_docs)
    )
    outputs_text = "\n\n====================\n\n".join(
        f"Topology: {name}\n\nOutput:\n{text}" for name, text in outputs_by_topology.items()
    )
    system = """You are a strict comparative evaluator.
Score each topology's synthesis against the rubric while comparing all candidates side-by-side.
Return JSON only using this schema:
{
  "results": {
    "<topology>": {
      "dimensions": {
        "accuracy": <float>,
        "contradictions": <float>,
        "integration_coherence": <float>,
        "concision": <float>
      },
      "reasoning": {
        "accuracy": "<short reason>",
        "contradictions": "<short reason>",
        "integration_coherence": "<short reason>",
        "concision": "<short reason>"
      },
      "overall_reasoning": "<1-3 sentences>",
      "rank": <int 1=best>
    }
  }
}
Use the full scale and avoid giving all candidates the same score.
"""
    user_message = f"""Apply this rubric:

{rubric}

Source documents:
{docs_text}

Candidates:
{outputs_text}
"""
    response = client.messages.create(
        model=MODEL,
        max_tokens=2048,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )
    text = _extract_json(response.content[0].text)
    parsed = json.loads(text)
    raw_results = parsed["results"]

    scored: dict[str, tuple[float, str]] = {}
    for topology, output_text in outputs_by_topology.items():
        item = raw_results[topology]
        dims = _normalize_dims(item["dimensions"], output_text)
        total = _compute_total_with_caps(dims)
        reasoning = _build_reasoning(
            dims,
            item.get("reasoning", {}),
            _word_count(output_text),
        )
        overall = item.get("overall_reasoning")
        if overall:
            reasoning = f"{reasoning}\n\nOverall: {overall}"
        scored[topology] = (total, reasoning)

    # Tie-break tiny epsilon by comparative rank to reduce score clustering.
    # Keeps one-decimal display stable while nudging exact ties before rounding.
    ranked = sorted(
        ((k, raw_results[k].get("rank", 999)) for k in scored.keys()),
        key=lambda x: x[1],
    )
    adjusted: dict[str, tuple[float, str]] = {}
    for topology, rank in ranked:
        base_score, reason = scored[topology]
        epsilon = max(0.0, (5 - rank)) * 0.02  # best gets tiny uplift
        adjusted[topology] = (round(_clamp(base_score + epsilon, 0.0, 10.0), 1), reason)

    return adjusted


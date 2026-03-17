"""Mesh topology: agents share a message board, iterate, then aggregator produces final synthesis."""

import anthropic
from typing import Any, Callable

MODEL = "claude-sonnet-4-20250514"

AGENT_SYSTEM = """You are a research synthesizer. You read source documents and other agents' takes. Produce a clear, concise take that captures agreements and contradictions. Update your view in light of others' takes when given. Output only your synthesis/take, no meta-commentary."""

AGGREGATOR_SYSTEM = """You are a final synthesizer. You receive multiple agents' takes (after they have seen each other's work). Produce a single, integrated synthesis of 400-500 words that merges the best of all takes: capture agreements and contradictions, and present a coherent, balanced document. Output only the synthesis text."""


def run(
    task_prompt: str,
    source_docs: list[str],
    client: anthropic.Anthropic,
    on_event: Callable[[dict[str, Any]], None] | None = None,
    topology_params: dict[str, Any] | None = None,
) -> tuple[str, int, int]:
    """Agents iteratively read all docs and each other's takes for N rounds, then aggregate."""
    agent_count = _read_int(topology_params, "agent_count", 3, min_value=2, max_value=8)
    rounds = _read_int(topology_params, "rounds", 2, min_value=1, max_value=5)
    agent_max_tokens = _read_int(
        topology_params, "agent_max_tokens", 512, min_value=64, max_value=4096
    )
    final_max_tokens = _read_int(
        topology_params, "final_max_tokens", 1024, min_value=64, max_value=4096
    )

    docs_text = "\n\n---\n\n".join(
        f"Document {i + 1}:\n{doc}" for i, doc in enumerate(source_docs)
    )
    total_input = 0
    total_output = 0

    # Round 1: each agent reads all docs, produces initial take.
    takes = []
    for i in range(agent_count):
        user = f"{task_prompt}\n\nSource documents:\n{docs_text}"
        if on_event:
            on_event(
                {
                    "kind": "agent_start",
                    "agent": f"agent_{i + 1}",
                    "stage": "round_1",
                    "content": "Initial take generation.",
                }
            )
        r = client.messages.create(
            model=MODEL,
            max_tokens=agent_max_tokens,
            system=AGENT_SYSTEM,
            messages=[{"role": "user", "content": user}],
        )
        takes.append(r.content[0].text)
        total_input += r.usage.input_tokens
        total_output += r.usage.output_tokens
        if on_event:
            on_event(
                {
                    "kind": "agent_output",
                    "agent": f"agent_{i + 1}",
                    "stage": "round_1",
                    "content": r.content[0].text,
                    "input_tokens": r.usage.input_tokens,
                    "output_tokens": r.usage.output_tokens,
                }
            )

    # Additional rounds: each agent reads all other agents' takes and updates.
    for round_index in range(2, rounds + 1):
        updated_takes = []
        for i in range(agent_count):
            others = "\n\n".join(
                f"Agent {j + 1}:\n{take}" for j, take in enumerate(takes) if j != i
            )
            user = (
                f"{task_prompt}\n\nSource documents:\n{docs_text}\n\n---\n\n"
                "Other agents' takes (consider these and update your view):\n\n"
                f"{others}\n\nProvide your updated take."
            )
            stage = f"round_{round_index}"
            if on_event:
                on_event(
                    {
                        "kind": "agent_start",
                        "agent": f"agent_{i + 1}",
                        "stage": stage,
                        "content": "Cross-read and update take.",
                    }
                )
            r = client.messages.create(
                model=MODEL,
                max_tokens=agent_max_tokens,
                system=AGENT_SYSTEM,
                messages=[{"role": "user", "content": user}],
            )
            updated_takes.append(r.content[0].text)
            total_input += r.usage.input_tokens
            total_output += r.usage.output_tokens
            if on_event:
                on_event(
                    {
                        "kind": "agent_output",
                        "agent": f"agent_{i + 1}",
                        "stage": stage,
                        "content": r.content[0].text,
                        "input_tokens": r.usage.input_tokens,
                        "output_tokens": r.usage.output_tokens,
                    }
                )
        takes = updated_takes

    # Aggregator: produce final synthesis from updated takes
    takes_text = "\n\n---\n\n".join(
        f"Agent {i + 1}:\n{t}" for i, t in enumerate(takes)
    )
    agg_user = f"Task: {task_prompt}\n\nAgent takes (after iterative cross-reading):\n{takes_text}"
    r_agg = client.messages.create(
        model=MODEL,
        max_tokens=final_max_tokens,
        system=AGGREGATOR_SYSTEM,
        messages=[{"role": "user", "content": agg_user}],
    )
    total_input += r_agg.usage.input_tokens
    total_output += r_agg.usage.output_tokens
    if on_event:
        on_event(
            {
                "kind": "agent_output",
                "agent": "aggregator",
                "stage": "final_synthesis",
                "content": r_agg.content[0].text,
                "input_tokens": r_agg.usage.input_tokens,
                "output_tokens": r_agg.usage.output_tokens,
            }
        )

    return r_agg.content[0].text, total_input, total_output


def _read_int(
    data: dict[str, Any] | None, key: str, default: int, min_value: int, max_value: int
) -> int:
    if not data or key not in data:
        return default
    try:
        value = int(data[key])
    except (TypeError, ValueError):
        return default
    return max(min_value, min(max_value, value))

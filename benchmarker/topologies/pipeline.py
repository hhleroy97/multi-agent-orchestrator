"""Pipeline topology: drafter → critic → refiner."""

import anthropic
from typing import Any, Callable

MODEL = "claude-sonnet-4-20250514"

DRAFTER_SYSTEM = """You are a research synthesizer. You read multiple source documents and produce a first-draft synthesis of 400-500 words that captures agreements and contradictions. The draft does not need to be perfect; it will be revised. Output only the draft synthesis."""

CRITIC_SYSTEM = """You are a critical reviewer. Given a draft synthesis and the original task, list specific weaknesses: missing contradictions, unsupported claims, unclear structure, redundancy, or deviation from the task. Be concise and actionable. Output a short bullet list of 3-6 specific critiques."""

REFINER_SYSTEM = """You are an editor. Given the original draft and a list of critiques, produce the final synthesis of 400-500 words. Address each critique; preserve what works. Output only the final synthesis text."""


def run(
    task_prompt: str,
    source_docs: list[str],
    client: anthropic.Anthropic,
    on_event: Callable[[dict[str, Any]], None] | None = None,
    topology_params: dict[str, Any] | None = None,
) -> tuple[str, int, int]:
    """Chain: drafter → critic → refiner."""
    draft_max_tokens = _read_int(
        topology_params, "draft_max_tokens", 1024, min_value=64, max_value=4096
    )
    critique_max_tokens = _read_int(
        topology_params, "critique_max_tokens", 512, min_value=64, max_value=4096
    )
    refine_max_tokens = _read_int(
        topology_params, "refine_max_tokens", 1024, min_value=64, max_value=4096
    )

    docs_text = "\n\n---\n\n".join(
        f"Document {i + 1}:\n{doc}" for i, doc in enumerate(source_docs)
    )
    user_for_drafter = f"{task_prompt}\n\n{docs_text}"

    total_input = 0
    total_output = 0

    # Agent 1: Drafter
    r1 = client.messages.create(
        model=MODEL,
        max_tokens=draft_max_tokens,
        system=DRAFTER_SYSTEM,
        messages=[{"role": "user", "content": user_for_drafter}],
    )
    draft = r1.content[0].text
    total_input += r1.usage.input_tokens
    total_output += r1.usage.output_tokens
    if on_event:
        on_event(
            {
                "kind": "agent_output",
                "agent": "drafter",
                "stage": "draft",
                "content": draft,
                "input_tokens": r1.usage.input_tokens,
                "output_tokens": r1.usage.output_tokens,
            }
        )

    # Agent 2: Critic
    user_for_critic = f"Task: {task_prompt}\n\nDraft synthesis:\n{draft}"
    r2 = client.messages.create(
        model=MODEL,
        max_tokens=critique_max_tokens,
        system=CRITIC_SYSTEM,
        messages=[{"role": "user", "content": user_for_critic}],
    )
    critique = r2.content[0].text
    total_input += r2.usage.input_tokens
    total_output += r2.usage.output_tokens
    if on_event:
        on_event(
            {
                "kind": "agent_output",
                "agent": "critic",
                "stage": "critique",
                "content": critique,
                "input_tokens": r2.usage.input_tokens,
                "output_tokens": r2.usage.output_tokens,
            }
        )

    # Agent 3: Refiner
    user_for_refiner = f"Draft:\n{draft}\n\nCritique:\n{critique}"
    r3 = client.messages.create(
        model=MODEL,
        max_tokens=refine_max_tokens,
        system=REFINER_SYSTEM,
        messages=[{"role": "user", "content": user_for_refiner}],
    )
    final = r3.content[0].text
    total_input += r3.usage.input_tokens
    total_output += r3.usage.output_tokens
    if on_event:
        on_event(
            {
                "kind": "agent_output",
                "agent": "refiner",
                "stage": "final_synthesis",
                "content": final,
                "input_tokens": r3.usage.input_tokens,
                "output_tokens": r3.usage.output_tokens,
            }
        )

    return final, total_input, total_output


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

"""Single-agent baseline: one agent performs the full synthesis."""

import anthropic
from typing import Any, Callable

MODEL = "claude-sonnet-4-20250514"

SYSTEM_PROMPT = """You are a research synthesizer. You read multiple source documents on a topic and produce a single, integrated synthesis that captures agreements and contradictions. You write clearly and concisely, and you do not add meta-commentary."""


def run(
    task_prompt: str,
    source_docs: list[str],
    client: anthropic.Anthropic,
    on_event: Callable[[dict[str, Any]], None] | None = None,
    topology_params: dict[str, Any] | None = None,
) -> tuple[str, int, int]:
    """One call: system prompt sets role, user message is task + all docs."""
    docs_text = "\n\n---\n\n".join(
        f"Document {i + 1}:\n{doc}" for i, doc in enumerate(source_docs)
    )
    user_message = f"{task_prompt}\n\n{docs_text}"

    if on_event:
        on_event(
            {
                "kind": "agent_start",
                "agent": "single_agent",
                "stage": "synthesis",
                "content": "Single agent started full synthesis.",
            }
        )

    max_tokens = _read_int(topology_params, "max_tokens", 1024, min_value=64, max_value=4096)

    response = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    text = response.content[0].text
    input_tokens = response.usage.input_tokens
    output_tokens = response.usage.output_tokens
    if on_event:
        on_event(
            {
                "kind": "agent_output",
                "agent": "single_agent",
                "stage": "synthesis",
                "content": text,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            }
        )
    return text, input_tokens, output_tokens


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

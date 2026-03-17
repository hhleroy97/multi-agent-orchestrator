"""Star topology: orchestrator fans out to N parallel workers, then collects and synthesizes."""

import anthropic
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable

MODEL = "claude-sonnet-4-20250514"

WORKER_SYSTEM = """You are a research assistant. Follow the instruction you are given. Use only the provided document(s). Output only what is asked—no preamble or meta-commentary."""

FINAL_ORCHESTRATOR_SYSTEM = """You are a research synthesizer. You receive the task description and the outputs from multiple workers. Produce a single synthesis of 400-500 words that integrates all worker outputs: capture agreements and contradictions across the sources, and present a coherent, balanced synthesis. Do not add meta-commentary. Output only the synthesis text."""


def _run_worker(
    client: anthropic.Anthropic,
    worker_id: str,
    instruction: str,
    docs_text: str,
    max_tokens: int,
    on_event: Callable[[dict[str, Any]], None] | None = None,
) -> tuple[str, int, int]:
    """Single worker call; returns (text, input_tokens, output_tokens)."""
    if on_event:
        on_event(
            {
                "kind": "agent_start",
                "agent": worker_id,
                "stage": "worker_task",
                "content": instruction,
            }
        )
    user_message = f"Instruction: {instruction}\n\nSource material:\n{docs_text}"
    response = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=WORKER_SYSTEM,
        messages=[{"role": "user", "content": user_message}],
    )
    text = response.content[0].text
    in_tok = response.usage.input_tokens
    out_tok = response.usage.output_tokens
    if on_event:
        on_event(
            {
                "kind": "agent_output",
                "agent": worker_id,
                "stage": "worker_task",
                "content": text,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
            }
        )
    return (text, in_tok, out_tok)


def run(
    task_prompt: str,
    source_docs: list[str],
    client: anthropic.Anthropic,
    on_event: Callable[[dict[str, Any]], None] | None = None,
    topology_params: dict[str, Any] | None = None,
) -> tuple[str, int, int]:
    """Orchestrator plans work, 3 workers run in parallel, orchestrator produces final synthesis."""
    worker_count = _read_int(topology_params, "worker_count", 3, min_value=2, max_value=8)
    planner_max_tokens = _read_int(
        topology_params, "planner_max_tokens", 512, min_value=64, max_value=4096
    )
    worker_max_tokens = _read_int(
        topology_params, "worker_max_tokens", 512, min_value=64, max_value=4096
    )
    final_max_tokens = _read_int(
        topology_params, "final_max_tokens", 1024, min_value=64, max_value=4096
    )

    docs_text = "\n\n---\n\n".join(
        f"Document {i + 1}:\n{doc}" for i, doc in enumerate(source_docs)
    )

    # Orchestrator: decide worker instructions
    orch_msg = f"Task: {task_prompt}\n\nDocuments:\n{docs_text}"
    orch_response = client.messages.create(
        model=MODEL,
        max_tokens=planner_max_tokens,
        system=_build_orchestrator_system(worker_count),
        messages=[{"role": "user", "content": orch_msg}],
    )
    orch_text = orch_response.content[0].text
    total_input = orch_response.usage.input_tokens
    total_output = orch_response.usage.output_tokens
    if on_event:
        on_event(
            {
                "kind": "agent_output",
                "agent": "orchestrator",
                "stage": "plan",
                "content": orch_text,
                "input_tokens": orch_response.usage.input_tokens,
                "output_tokens": orch_response.usage.output_tokens,
            }
        )

    # Parse JSON from orchestrator (allow for markdown code block)
    raw = orch_text.strip()
    if raw.startswith("```"):
        lines = raw.split("\n")
        raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    plan = json.loads(raw)
    instructions = [plan.get(f"worker_{i + 1}", "") for i in range(worker_count)]
    instructions = [i for i in instructions if i]
    if len(instructions) != worker_count:
        raise ValueError("Planner did not return the expected worker instruction keys.")

    # Parallel worker calls
    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        futures = [
            executor.submit(
                _run_worker,
                client,
                f"worker_{i + 1}",
                inst,
                docs_text,
                worker_max_tokens,
                on_event,
            )
            for i, inst in enumerate(instructions)
        ]
        worker_results = [f.result() for f in as_completed(futures)]

    for text, inp, out in worker_results:
        total_input += inp
        total_output += out

    worker_outputs = "\n\n---\n\n".join(
        f"Worker {i + 1}:\n{r[0]}" for i, r in enumerate(worker_results)
    )

    # Final orchestrator: synthesize from worker outputs
    final_msg = f"Original task: {task_prompt}\n\nWorker outputs:\n{worker_outputs}"
    final_response = client.messages.create(
        model=MODEL,
        max_tokens=final_max_tokens,
        system=FINAL_ORCHESTRATOR_SYSTEM,
        messages=[{"role": "user", "content": final_msg}],
    )
    total_input += final_response.usage.input_tokens
    total_output += final_response.usage.output_tokens
    if on_event:
        on_event(
            {
                "kind": "agent_output",
                "agent": "orchestrator",
                "stage": "final_synthesis",
                "content": final_response.content[0].text,
                "input_tokens": final_response.usage.input_tokens,
                "output_tokens": final_response.usage.output_tokens,
            }
        )

    return final_response.content[0].text, total_input, total_output


def _build_orchestrator_system(worker_count: int) -> str:
    keys = ", ".join(f'"worker_{i + 1}"' for i in range(worker_count))
    return (
        "You are an orchestrator. Given a synthesis task and a list of source documents, "
        f'you decide how to split the work across {worker_count} workers. '
        f'You output a JSON object with exactly {worker_count} keys: {keys}. '
        "Each value is a short instruction (1-2 sentences) for that worker. "
        "Be specific so each worker has a clear, distinct job. "
        "Output only the JSON, no other text."
    )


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

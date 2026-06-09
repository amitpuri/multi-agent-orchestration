"""
synthesis_agent.py
------------------
Specialized synthesis agent for multi-agent orchestration system.
Handles integration of information from multiple sources and coherent output generation.
Implements A2A protocol with advanced synthesis patterns.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


# ── Anthropic client ──────────────────────────────────────────────────────────

claude = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))
MODEL = "claude-sonnet-4-20250514"

app = FastAPI(title="Synthesis Agent", version="1.0.0")

AGENT_PORT = 9996


# ── A2A data models ────────────────────────────────────────────────────────────

class TextPart(BaseModel):
    kind: str = "text"
    text: str


class Message(BaseModel):
    role: str = "user"
    parts: list[TextPart]


class TaskRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    message: Message


class TaskStatus(BaseModel):
    state: str
    message: str | None = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class TaskResult(BaseModel):
    parts: list[TextPart]


class TaskResponse(BaseModel):
    id: str
    status: TaskStatus
    result: TaskResult | None = None


# ── Agent Card ─────────────────────────────────────────────────────────────────

AGENT_CARD: dict[str, Any] = {
    "name": "synthesis-agent",
    "description": (
        "Specialized synthesis agent for multi-agent orchestration. "
        "Handles integration of information from multiple sources and coherent output generation. "
        "Specializes in combining diverse information into unified, coherent responses."
    ),
    "version": "1.0.0",
    "url": f"http://localhost:{AGENT_PORT}",
    "capabilities": {"streaming": False, "pushNotifications": False},
    "skills": [
        {
            "id": "synthesis",
            "name": "Information synthesis",
            "description": "Synthesize information from multiple sources",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
        {
            "id": "integration",
            "name": "Knowledge integration",
            "description": "Integrate diverse knowledge into coherent output",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
        {
            "id": "summary",
            "name": "Comprehensive summary",
            "description": "Create comprehensive summaries of complex information",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
    ],
    "defaultInputModes": ["text"],
    "defaultOutputModes": ["text"],
}


# ══════════════════════════════════════════════════════════════════════════════
# Synthesis Engine
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class SynthesisStrategy:
    """Strategy for synthesizing information."""
    approach: str
    focus_areas: list[str]
    coherence_level: str


def detect_synthesis_type(query: str) -> SynthesisStrategy:
    """
    Detect the type of synthesis needed and select appropriate strategy.
    """
    query_lower = query.lower()
    
    if any(word in query_lower for word in ["combine", "merge", "integrate", "together"]):
        return SynthesisStrategy(
            approach="integrative",
            focus_areas=["common_themes", "complementary_info", "conflicts"],
            coherence_level="high"
        )
    elif any(word in query_lower for word in ["summary", "summarize", "overview"]):
        return SynthesisStrategy(
            approach="summarization",
            focus_areas=["key_points", "main_themes", "essential_info"],
            coherence_level="medium"
        )
    elif any(word in query_lower for word in ["compare", "contrast", "difference"]):
        return SynthesisStrategy(
            approach="comparative",
            focus_areas=["similarities", "differences", "relationships"],
            coherence_level="high"
        )
    else:
        return SynthesisStrategy(
            approach="general",
            focus_areas=["clarity", "completeness", "coherence"],
            coherence_level="medium"
        )


def perform_synthesis(query: str, strategy: SynthesisStrategy) -> str:
    """
    Perform synthesis using the selected strategy.
    """
    system_prompt = f"""You are an expert synthesizer using {strategy.approach} synthesis.
Focus areas: {', '.join(strategy.focus_areas)}
Coherence level: {strategy.coherence_level}

For every synthesis provide:
1. Integrated overview
2. Key themes and patterns
3. Connections between information
4. Coherent conclusion
5. Source attribution when relevant

Ensure the output flows logically and maintains high coherence."""

    resp = claude.messages.create(
        model=MODEL,
        max_tokens=2048,
        system=system_prompt,
        messages=[{"role": "user", "content": query}],
    )
    return resp.content[0].text


def evaluate_coherence(original_query: str, synthesis: str) -> tuple[bool, list[str]]:
    """
    Evaluate the coherence and completeness of the synthesis.
    """
    evaluation_prompt = f"""You are a coherence evaluator. Assess if this synthesis is coherent and complete.

Original query: {original_query}

Synthesis to evaluate:
{synthesis}

Evaluate for:
- Logical flow and coherence
- Completeness relative to query
- Clarity and readability
- Appropriate structure

Return ONLY JSON:
{
  "coherent": true | false,
  "issues": ["issue 1", "issue 2"]
}"""

    resp = claude.messages.create(
        model=MODEL,
        max_tokens=512,
        messages=[{"role": "user", "content": evaluation_prompt}],
    )
    
    try:
        data = json.loads(resp.content[0].text.strip())
        return data.get("coherent", True), data.get("issues", [])
    except json.JSONDecodeError:
        return True, []


def synthesize_with_evaluation(query: str) -> tuple[str, int]:
    """
    Perform synthesis with coherence evaluation and revision if needed.
    Returns (final_synthesis, revision_count).
    """
    print(f"[synthesis-agent] detecting synthesis type…")
    strategy = detect_synthesis_type(query)
    print(f"[synthesis-agent] using strategy: {strategy.approach} synthesis")

    print(f"[synthesis-agent] performing synthesis…")
    synthesis = perform_synthesis(query, strategy)

    print(f"[synthesis-agent] evaluating coherence…")
    is_coherent, issues = evaluate_coherence(query, synthesis)

    if is_coherent:
        print("[synthesis-agent] evaluation: passed ✓")
        return synthesis, 0

    print(f"[synthesis-agent] evaluation: found {len(issues)} issue(s)")
    for issue in issues:
        print(f"  · {issue}")

    # Revise synthesis addressing the issues
    revision_prompt = f"""Original query: {query}

Your synthesis:
{synthesis}

The following coherence issues were identified:
{chr(10).join(f'- {issue}' for issue in issues)}

Please revise your synthesis to improve coherence while maintaining the original approach."""
    
    resp = claude.messages.create(
        model=MODEL,
        max_tokens=2048,
        messages=[{"role": "user", "content": revision_prompt}],
    )
    
    revised_synthesis = resp.content[0].text
    return revised_synthesis, 1


# ── A2A endpoints ─────────────────────────────────────────────────────────────

@app.get("/.well-known/agent.json")
async def agent_card():
    return JSONResponse(content=AGENT_CARD)


@app.get("/")
async def root():
    return JSONResponse(content=AGENT_CARD)


@app.post("/tasks/send")
async def handle_task(task: TaskRequest) -> TaskResponse:
    """
    A2A entrypoint. Performs synthesis with coherence evaluation.
    """
    user_text = "\n".join(
        p.text for p in task.message.parts if p.kind == "text"
    ).strip()

    if not user_text:
        raise HTTPException(status_code=400, detail="No text content in task message")

    print(f"\n[synthesis-agent] task {task.id[:8]}…: {user_text[:80]}")

    try:
        answer, revisions = synthesize_with_evaluation(user_text)
        if revisions:
            answer += f"\n\n_(Synthesis was refined {revisions} time(s) after coherence evaluation.)_"
    except anthropic.APIError as exc:
        return TaskResponse(
            id=task.id,
            status=TaskStatus(state="failed", message=str(exc)),
        )

    return TaskResponse(
        id=task.id,
        status=TaskStatus(state="completed"),
        result=TaskResult(parts=[TextPart(kind="text", text=answer)]),
    )


@app.post("/tasks/sendSubscribe")
async def handle_task_streaming(task: TaskRequest):
    """Streaming stub — delegates to synchronous handler."""
    return await handle_task(task)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=AGENT_PORT)
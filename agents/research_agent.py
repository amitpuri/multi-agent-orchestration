"""
research_agent.py
-----------------
Specialized research agent for multi-agent orchestration system.
Handles information gathering, investigation, and knowledge synthesis.
Implements A2A protocol with reflection/critic pattern for quality control.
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

app = FastAPI(title="Research Agent", version="1.0.0")

AGENT_PORT = 9998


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
    "name": "research-agent",
    "description": (
        "Specialized research agent for multi-agent orchestration. "
        "Handles information gathering, investigation, and knowledge synthesis. "
        "Implements reflection/critic pattern for quality control. "
        "Specializes in comprehensive research across multiple domains."
    ),
    "version": "1.0.0",
    "url": f"http://localhost:{AGENT_PORT}",
    "capabilities": {"streaming": False, "pushNotifications": False},
    "skills": [
        {
            "id": "research",
            "name": "Comprehensive research",
            "description": "Deep-dive research on any topic with structured output",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
        {
            "id": "search",
            "name": "Information search",
            "description": "Search and gather specific information",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
        {
            "id": "investigation",
            "name": "Detailed investigation",
            "description": "Thorough investigation of complex topics",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
    ],
    "defaultInputModes": ["text"],
    "defaultOutputModes": ["text"],
}


# ══════════════════════════════════════════════════════════════════════════════
# Pattern: Reflection / Critic for Quality Control
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class CriticVerdict:
    approved: bool
    issues: list[str]


# Drafter prompt - optimized for research output
DRAFTER_SYSTEM = """You are a precise research assistant.
For every research task produce:
1. A 2-3 sentence executive summary
2. Three to five key bullet points (concrete and specific)
3. Source attribution when applicable
Keep responses under 400 words and ensure factual accuracy."""


# Critic prompt - adversarial to prevent rubber-stamping
CRITIC_SYSTEM = """You are an adversarial research reviewer evaluating AI-generated research.
Your job is to find genuine problems, not to praise.

Check for:
- Vague or unsupported claims
- Missing key information that would be expected
- Internal contradictions
- Factual inaccuracies
- Claims that don't address the original query

Respond with ONLY a JSON object — no prose, no markdown:
{
  "approved": true | false,
  "issues": ["issue 1", "issue 2"]
}"""


def _draft(query: str) -> str:
    """Phase 1: produce initial research draft."""
    resp = claude.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=DRAFTER_SYSTEM,
        messages=[{"role": "user", "content": query}],
    )
    return resp.content[0].text


def _critique(query: str, draft: str) -> CriticVerdict:
    """Phase 2: adversarial critic evaluates the draft."""
    resp = claude.messages.create(
        model=MODEL,
        max_tokens=256,
        system=CRITIC_SYSTEM,
        messages=[{
            "role": "user",
            "content": (
                f"Original query:\n{query}\n\n"
                f"Research draft to review:\n{draft}"
            )
        }],
    )
    raw = resp.content[0].text.strip()
    try:
        data = json.loads(raw)
        return CriticVerdict(
            approved=bool(data.get("approved", True)),
            issues=data.get("issues", []),
        )
    except json.JSONDecodeError:
        return CriticVerdict(approved=True, issues=[])


def _revise(query: str, draft: str, issues: list[str]) -> str:
    """Revision pass: drafter fixes only the identified issues."""
    issues_text = "\n".join(f"- {i}" for i in issues)
    resp = claude.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=DRAFTER_SYSTEM,
        messages=[
            {"role": "user", "content": query},
            {"role": "assistant", "content": draft},
            {"role": "user", "content": (
                "The following issues were found in your research. "
                "Please produce a revised answer that addresses them. "
                "Do not introduce new problems.\n\n"
                f"Issues:\n{issues_text}"
            )},
        ],
    )
    return resp.content[0].text


def reflect_and_answer(query: str) -> tuple[str, int]:
    """
    Full Reflection pipeline for research.
    Returns (final_answer, revision_count).
    """
    print(f"[research-agent] phase 1: drafting …")
    draft = _draft(query)

    print(f"[research-agent] phase 2: critiquing …")
    verdict = _critique(query, draft)

    if verdict.approved:
        print("[research-agent] critic: approved ✓")
        return draft, 0

    print(f"[research-agent] critic: found {len(verdict.issues)} issue(s)")
    for issue in verdict.issues:
        print(f"  · {issue}")

    print("[research-agent] phase 3: revising …")
    revised = _revise(query, draft, verdict.issues)
    return revised, 1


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
    A2A entrypoint. Runs the Reflection pipeline and returns the final answer.
    """
    user_text = "\n".join(
        p.text for p in task.message.parts if p.kind == "text"
    ).strip()

    if not user_text:
        raise HTTPException(status_code=400, detail="No text content in task message")

    print(f"\n[research-agent] task {task.id[:8]}…: {user_text[:80]}")

    try:
        answer, revisions = reflect_and_answer(user_text)
        if revisions:
            answer += f"\n\n_(Research was revised {revisions} time(s) after internal quality review.)_"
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
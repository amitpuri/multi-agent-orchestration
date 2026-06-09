"""
analysis_agent.py
-----------------
Specialized analysis agent for multi-agent orchestration system.
Handles data analysis, reasoning, and logical deduction.
Implements A2A protocol with structured analytical approaches.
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

app = FastAPI(title="Analysis Agent", version="1.0.0")

AGENT_PORT = 9997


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
    "name": "analysis-agent",
    "description": (
        "Specialized analysis agent for multi-agent orchestration. "
        "Handles data analysis, logical reasoning, and systematic evaluation. "
        "Specializes in breaking down complex problems and providing structured analysis."
    ),
    "version": "1.0.0",
    "url": f"http://localhost:{AGENT_PORT}",
    "capabilities": {"streaming": False, "pushNotifications": False},
    "skills": [
        {
            "id": "analysis",
            "name": "Data analysis",
            "description": "Analyze data and provide structured insights",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
        {
            "id": "reasoning",
            "name": "Logical reasoning",
            "description": "Apply logical reasoning to solve problems",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
        {
            "id": "data-analysis",
            "name": "Comprehensive data analysis",
            "description": "Deep analysis of data patterns and trends",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
    ],
    "defaultInputModes": ["text"],
    "defaultOutputModes": ["text"],
}


# ══════════════════════════════════════════════════════════════════════════════
# Analysis Engine
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class AnalysisFramework:
    """Framework for structured analysis."""
    approach: str
    methodology: str
    output_format: str


def detect_analysis_type(query: str) -> AnalysisFramework:
    """
    Detect the type of analysis needed and select appropriate framework.
    """
    query_lower = query.lower()
    
    if any(word in query_lower for word in ["data", "statistics", "numbers", "quantitative"]):
        return AnalysisFramework(
            approach="quantitative",
            methodology="statistical_analysis",
            output_format="structured_data_insights"
        )
    elif any(word in query_lower for word in ["compare", "difference", "versus", "vs"]):
        return AnalysisFramework(
            approach="comparative",
            methodology="comparative_analysis",
            output_format="comparison_matrix"
        )
    elif any(word in query_lower for word in ["cause", "effect", "impact", "consequence"]):
        return AnalysisFramework(
            approach="causal",
            methodology="causal_analysis",
            output_format="causal_chain"
        )
    else:
        return AnalysisFramework(
            approach="qualitative",
            methodology="systematic_analysis",
            output_format="structured_insights"
        )


def perform_analysis(query: str, framework: AnalysisFramework) -> str:
    """
    Perform analysis using the selected framework.
    """
    system_prompt = f"""You are a systematic analyst using {framework.approach} analysis.
Your methodology: {framework.methodology}
Output format: {framework.output_format}

For every analysis provide:
1. Problem breakdown
2. Key factors or variables
3. Analysis approach
4. Findings and insights
5. Limitations and assumptions

Be precise, logical, and structured."""

    resp = claude.messages.create(
        model=MODEL,
        max_tokens=1536,
        system=system_prompt,
        messages=[{"role": "user", "content": query}],
    )
    return resp.content[0].text


def validate_analysis(original_query: str, analysis: str) -> tuple[bool, list[str]]:
    """
    Validate the analysis for completeness and accuracy.
    """
    validation_prompt = f"""You are an analysis validator. Check if this analysis adequately addresses the query.

Original query: {original_query}

Analysis to validate:
{analysis}

Check for:
- Does it directly address the query?
- Are the conclusions supported by evidence?
- Is the reasoning sound and logical?
- Are important considerations missing?

Return ONLY JSON:
{
  "valid": true | false,
  "issues": ["issue 1", "issue 2"]
}"""

    resp = claude.messages.create(
        model=MODEL,
        max_tokens=512,
        messages=[{"role": "user", "content": validation_prompt}],
    )
    
    try:
        data = json.loads(resp.content[0].text.strip())
        return data.get("valid", True), data.get("issues", [])
    except json.JSONDecodeError:
        return True, []


def analyze_with_validation(query: str) -> tuple[str, int]:
    """
    Perform analysis with validation and revision if needed.
    Returns (final_analysis, revision_count).
    """
    print(f"[analysis-agent] detecting analysis type…")
    framework = detect_analysis_type(query)
    print(f"[analysis-agent] using framework: {framework.approach} analysis")

    print(f"[analysis-agent] performing analysis…")
    analysis = perform_analysis(query, framework)

    print(f"[analysis-agent] validating analysis…")
    is_valid, issues = validate_analysis(query, analysis)

    if is_valid:
        print("[analysis-agent] validation: passed ✓")
        return analysis, 0

    print(f"[analysis-agent] validation: found {len(issues)} issue(s)")
    for issue in issues:
        print(f"  · {issue}")

    # Revise analysis addressing the issues
    revision_prompt = f"""Original query: {query}

Your analysis:
{analysis}

The following issues were identified:
{chr(10).join(f'- {issue}' for issue in issues)}

Please revise your analysis to address these issues while maintaining the original framework."""
    
    resp = claude.messages.create(
        model=MODEL,
        max_tokens=1536,
        messages=[{"role": "user", "content": revision_prompt}],
    )
    
    revised_analysis = resp.content[0].text
    return revised_analysis, 1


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
    A2A entrypoint. Performs analysis with validation.
    """
    user_text = "\n".join(
        p.text for p in task.message.parts if p.kind == "text"
    ).strip()

    if not user_text:
        raise HTTPException(status_code=400, detail="No text content in task message")

    print(f"\n[analysis-agent] task {task.id[:8]}…: {user_text[:80]}")

    try:
        answer, revisions = analyze_with_validation(user_text)
        if revisions:
            answer += f"\n\n_(Analysis was revised {revisions} time(s) after validation.)_"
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
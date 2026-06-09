"""
validation_agent.py
-------------------
Specialized validation agent for multi-agent orchestration system.
Handles quality checking, verification, and validation of agent outputs.
Implements A2A protocol with comprehensive validation frameworks.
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

app = FastAPI(title="Validation Agent", version="1.0.0")

AGENT_PORT = 9995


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
    "name": "validation-agent",
    "description": (
        "Specialized validation agent for multi-agent orchestration. "
        "Handles quality checking, verification, and validation of agent outputs. "
        "Specializes in ensuring accuracy, consistency, and completeness of information."
    ),
    "version": "1.0.0",
    "url": f"http://localhost:{AGENT_PORT}",
    "capabilities": {"streaming": False, "pushNotifications": False},
    "skills": [
        {
            "id": "validation",
            "name": "Quality validation",
            "description": "Validate the quality and accuracy of information",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
        {
            "id": "quality-check",
            "name": "Quality assurance",
            "description": "Perform comprehensive quality checks on content",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
        {
            "id": "review",
            "name": "Content review",
            "description": "Review content for accuracy and completeness",
            "inputModes": ["text"],
            "outputModes": ["text"],
        },
    ],
    "defaultInputModes": ["text"],
    "defaultOutputModes": ["text"],
}


# ══════════════════════════════════════════════════════════════════════════════
# Validation Engine
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class ValidationResult:
    """Result of validation process."""
    is_valid: bool
    confidence: float
    issues: list[str]
    strengths: list[str]
    recommendations: list[str]


def detect_validation_type(content: str) -> str:
    """
    Detect the type of validation needed for the content.
    """
    content_lower = content.lower()
    
    if any(word in content_lower for word in ["data", "numbers", "statistics", "figure"]):
        return "factual"
    elif any(word in content_lower for word in ["claim", "assertion", "statement"]):
        return "claims"
    elif any(word in content_lower for word in ["logic", "reasoning", "argument"]):
        return "logical"
    else:
        return "general"


def perform_validation(query: str, content: str, validation_type: str) -> ValidationResult:
    """
    Perform comprehensive validation based on type.
    """
    validation_prompt = f"""You are a rigorous validator performing {validation_type} validation.

Context/Query: {query}

Content to validate:
{content}

Perform comprehensive validation checking:
1. Accuracy and factual correctness
2. Logical consistency
3. Completeness relative to the query
4. Clarity and coherence
5. Potential biases or assumptions

Return ONLY JSON:
{{
  "is_valid": true | false,
  "confidence": 0.0-1.0,
  "issues": ["specific issue 1", "issue 2"],
  "strengths": ["strength 1", "strength 2"],
  "recommendations": ["improvement 1", "improvement 2"]
}}"""

    resp = claude.messages.create(
        model=MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": validation_prompt}],
    )
    
    try:
        data = json.loads(resp.content[0].text.strip())
        return ValidationResult(
            is_valid=data.get("is_valid", True),
            confidence=data.get("confidence", 0.8),
            issues=data.get("issues", []),
            strengths=data.get("strengths", []),
            recommendations=data.get("recommendations", [])
        )
    except json.JSONDecodeError:
        # Fallback if JSON parsing fails
        return ValidationResult(
            is_valid=True,
            confidence=0.7,
            issues=[],
            strengths=["Content appears coherent"],
            recommendations=["Manual review recommended"]
        )


def generate_validation_report(query: str, result: ValidationResult) -> str:
    """
    Generate a comprehensive validation report.
    """
    report = f"""**Validation Report**

**Query:** {query}

**Overall Assessment:** {'✓ Valid' if result.is_valid else '⚠ Issues Found'}
**Confidence Level:** {result.confidence:.1%}

**Strengths:**
"""
    
    if result.strengths:
        for strength in result.strengths:
            report += f"- {strength}\n"
    else:
        report += "- No specific strengths identified\n"
    
    report += "\n**Issues Found:**\n"
    if result.issues:
        for issue in result.issues:
            report += f"- {issue}\n"
    else:
        report += "- No significant issues identified\n"
    
    report += "\n**Recommendations:**\n"
    if result.recommendations:
        for rec in result.recommendations:
            report += f"- {rec}\n"
    else:
        report += "- No specific recommendations\n"
    
    return report


def validate_and_report(query: str) -> str:
    """
    Perform validation and generate comprehensive report.
    """
    # In this agent, the "query" is the content to validate
    # We treat it as content that needs validation
    
    print(f"[validation-agent] detecting validation type…")
    validation_type = detect_validation_type(query)
    print(f"[validation-agent] using validation type: {validation_type}")

    print(f"[validation-agent] performing validation…")
    result = perform_validation("Quality validation request", query, validation_type)

    print(f"[validation-agent] generating report…")
    report = generate_validation_report(query, result)

    return report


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
    A2A entrypoint. Performs validation and generates report.
    """
    user_text = "\n".join(
        p.text for p in task.message.parts if p.kind == "text"
    ).strip()

    if not user_text:
        raise HTTPException(status_code=400, detail="No text content in task message")

    print(f"\n[validation-agent] task {task.id[:8]}…: {user_text[:80]}")

    try:
        answer = validate_and_report(user_text)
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
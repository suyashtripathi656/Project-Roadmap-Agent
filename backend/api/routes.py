"""API routes for the Project Roadmap Agent."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any, AsyncGenerator, Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from api.rate_limiter import limiter

logger = logging.getLogger(__name__)
router = APIRouter()

_MAX_DESC_LEN = int(os.environ.get("DESCRIPTION_MAX_LENGTH", "2000"))
_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT_SECONDS", "120"))


# ── Request / Response models ────────────────────────────────────────────

class GenerateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=10, max_length=4000)
    skip_clarify: bool = False


class DoubtMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=16000)


class DoubtRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    project_title: str = Field(default="", max_length=200)
    project_description: str = Field(default="", max_length=4000)
    roadmap: dict[str, Any] = Field(default_factory=dict)
    history: list[DoubtMessage] = Field(default_factory=list, max_length=20)


# ── SSE helper ───────────────────────────────────────────────────────────

def _sse_event(event: str, data: dict) -> str:
    """Format a single SSE event string."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


# ── Agent execution with progress streaming ─────────────────────────────

async def _run_agent_stream(
    title: str, description: str, skip_clarify: bool
) -> AsyncGenerator[str, None]:
    """Run the LangGraph agent and yield SSE events for each step.

    Because LangGraph's invoke() is synchronous, we run each node
    observation in a thread pool via asyncio.to_thread.
    """
    # Import here to avoid circular imports & allow lazy loading
    try:
        from agent.graph import roadmap_graph
    except Exception as e:
        yield _sse_event("error", {"message": f"Failed to load agent: {e!s}"})
        return

    # Step-label mapping for user-friendly progress messages
    step_labels = {
        "parse_input": ("parse", "Validating your input..."),
        "clarify": ("clarify", "Analyzing project description..."),
        "classify_project": ("classify", "Classifying project type..."),
        "research": ("research", "Researching current best practices..."),
        "decompose": ("decompose", "Building your roadmap..."),
        "self_check": ("self_check", "Reviewing roadmap for gaps..."),
        "format_output": ("format", "Formatting final roadmap..."),
    }

    initial_state = {
        "project_title": title,
        "project_description": description,
        "skip_clarify": skip_clarify,
    }

    try:
        # Stream node-by-node using LangGraph's stream()
        # Each chunk is a dict with the node name as key
        def run_stream():
            """Run the graph stream synchronously (called via to_thread)."""
            results = []
            for chunk in roadmap_graph.stream(initial_state):
                results.append(chunk)
            return results

        # Send initial progress
        yield _sse_event("progress", {
            "step": "start",
            "message": "Starting roadmap generation...",
        })

        # Run the graph in a thread WITH a timeout
        try:
            chunks = await asyncio.wait_for(
                asyncio.to_thread(run_stream),
                timeout=_TIMEOUT,
            )
        except asyncio.TimeoutError:
            yield _sse_event("error", {
                "message": f"Request timed out after {_TIMEOUT} seconds. The server may be under heavy load. Please try again.",
            })
            return

        # Process results and emit SSE events
        final_state = {}
        for chunk in chunks:
            # Each chunk is {node_name: state_update}
            for node_name, state_update in chunk.items():
                final_state.update(state_update)

                # Emit progress event
                if node_name in step_labels:
                    step, message = step_labels[node_name]
                    yield _sse_event("progress", {
                        "step": step,
                        "message": message,
                    })

                # Check for early termination (clarification needed)
                if (
                    node_name == "clarify"
                    and state_update.get("needs_clarification")
                ):
                    yield _sse_event("clarification_questions", {
                        "questions": state_update.get(
                            "clarification_questions", []
                        ),
                    })
                    return

        # Emit the final roadmap
        roadmap = final_state.get("roadmap", {})
        markdown = final_state.get("formatted_output", "")

        yield _sse_event("complete", {
            "roadmap": roadmap,
            "markdown": markdown,
        })

    except ValueError as e:
        yield _sse_event("error", {"message": str(e)})
    except Exception as e:
        yield _sse_event("error", {
            "message": f"An unexpected error occurred: {e!s}",
        })


# ── Endpoints ────────────────────────────────────────────────────────────

@router.post("/generate")
@limiter.limit(os.environ.get("RATE_LIMIT", "10/hour"))
async def generate_roadmap(body: GenerateRequest, request: Request):
    """Generate a project roadmap via SSE stream.

    Returns a stream of Server-Sent Events:
    - event: progress — step-by-step status updates
    - event: clarification — a question the user should answer
    - event: complete — the final roadmap (JSON + markdown)
    - event: error — something went wrong
    """
    # Enforce description length from env (pydantic handles up to 2000)
    if len(body.description) > _MAX_DESC_LEN:
        raise HTTPException(
            status_code=422,
            detail=f"Description must be at most {_MAX_DESC_LEN} characters.",
        )

    return StreamingResponse(
        _run_agent_stream(body.title, body.description, body.skip_clarify),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable Nginx buffering
        },
    )


@router.post("/doubt")
@limiter.limit(os.environ.get("DOUBT_RATE_LIMIT", "60/hour"))
async def ask_doubt(body: DoubtRequest, request: Request):
    """Answer a user's doubt about their completed project roadmap."""
    try:
        from agent.doubt_assistant import answer_doubt
    except Exception:
        logger.exception("Failed to load doubt assistant")
        raise HTTPException(
            status_code=500,
            detail="Doubt assistant is temporarily unavailable.",
        )

    history_payload = [
        {"role": msg.role, "content": msg.content} for msg in body.history
    ]

    try:
        answer = await asyncio.wait_for(
            asyncio.to_thread(
                answer_doubt,
                question=body.question,
                project_title=body.project_title,
                project_description=body.project_description,
                roadmap=body.roadmap,
                history=history_payload,
            ),
            timeout=_TIMEOUT,
        )
    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=504,
            detail="Doubt assistant timed out. Please try again.",
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception:
        logger.exception("Doubt assistant failed to generate a response")
        raise HTTPException(
            status_code=502,
            detail="Unable to reach the AI assistant right now. Please try again.",
        )

    return {"answer": answer}


@router.get("/health")
async def health_check():
    """Health check endpoint for Render."""
    return {"status": "ok", "service": "project-roadmap-agent"}

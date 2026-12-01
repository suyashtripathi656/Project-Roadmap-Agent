"""FastAPI application entry point.

Configures CORS, rate limiting, and error handlers.
Start with:  uvicorn api.main:app --reload
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

# Load .env file before importing routes/limiter so env vars are available
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
load_dotenv()

from api.rate_limiter import limiter
from api.routes import router

# ── App ──────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Project Roadmap Agent",
    description=(
        "An AI-powered agent that generates structured project roadmaps. "
        "Powered by LangGraph + Groq."
    ),
    version="1.0.0",
)

# ── Rate limiting ────────────────────────────────────────────────────────

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ── CORS ─────────────────────────────────────────────────────────────────

_allowed_origins = os.environ.get(
    "ALLOWED_ORIGINS",
    "http://localhost:5500,http://localhost:3000,http://127.0.0.1:5500",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in _allowed_origins],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Retry-After"],
)

# ── Routes ───────────────────────────────────────────────────────────────

app.include_router(router, prefix="/api")


# ── Root redirect ────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {
        "service": "Project Roadmap Agent API",
        "docs": "/docs",
        "health": "/api/health",
    }

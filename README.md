# Project Roadmap Agent

An autonomous AI agent that takes a project title and description and generates a structured, phase-by-phase development roadmap. Built with LangGraph, FastAPI, Groq, and plain HTML/JS.

## 🔗 Live Demo
[Try it live on Vercel](https://your-app.vercel.app) *(Replace with actual URL after deploy)*

## 🧠 Agent Architecture

```mermaid
graph LR
    subgraph "Vercel (free)"
        FE["Frontend<br/>HTML/CSS/JS"]
    end

    subgraph "Render (free)"
        API["FastAPI"]
        LG["LangGraph Agent"]
        RL["SlowAPI Rate Limiter"]
    end

    subgraph "Groq"
        GROQ["openai/gpt-oss-120b"]
        WS["Web Search Tool"]
    end

    FE -- "POST /generate + SSE" --> API
    API --> RL
    RL --> LG
    LG --> GROQ
    GROQ --> WS
```

### Agent Loop (LangGraph)
1. **Parse**: Validates input.
2. **Clarify**: If vague, pauses and asks the user ONE clarifying question.
3. **Classify**: Determines project type (web app, ML, etc.) and extracts metadata.
4. **Research**: Uses DuckDuckGo web search to find current best-practice tools.
5. **Decompose**: Breaks project into phases, tasks, estimates, and dependencies.
6. **Self-Check**: Reviews for gaps. Capped at 1 revision loop.
7. **Output**: Formats to Markdown/JSON.

## 🚀 Setup & Local Development

### 1. Backend (FastAPI + LangGraph)
Requires Python 3.10+

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# Mac/Linux: source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

#### Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | ✅ | — | Your Groq API key |
| `GROQ_MODEL` | ❌ | `openai/gpt-oss-120b` | Primary Groq model name |
| `GROQ_MODEL_FALLBACK` | ❌ | `openai/gpt-oss-20b` | Fallback model (auto-retry on primary failure) |
| `RATE_LIMIT` | ❌ | `10/hour` | Per-IP rate limit |
| `MAX_TOKENS_PER_CALL` | ❌ | `4096` | Max output tokens per LLM call |
| `REQUEST_TIMEOUT_SECONDS` | ❌ | `120` | SSE request timeout |
| `ALLOWED_ORIGINS` | ❌ | `*` | CORS allowed origins (comma-separated) |
| `DESCRIPTION_MAX_LENGTH` | ❌ | `2000` | Max chars for project description |

Start the API server:
```bash
uvicorn api.main:app --reload
```
The API will run at `http://localhost:8000`.

### 2. Frontend (HTML/JS)
The frontend has zero build step. Just serve it using a local static server.
If you use VS Code, install the "Live Server" extension and open `frontend/index.html`.
Alternatively, use Python:
```bash
cd frontend
python -m http.server 5500
```
Open `http://localhost:5500` in your browser.

## 🌍 Deployment Guide

### Backend → Render (Free Tier)
1. Push this repo to GitHub.
2. Go to [Render](https://render.com) > New Web Service.
3. Connect repo, set root directory to `backend`.
4. Build Command: `pip install -r requirements.txt`
5. Start Command: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
6. Add Env Vars: `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_MODEL_FALLBACK`, `ALLOWED_ORIGINS` (your Vercel URL), `RATE_LIMIT` (e.g. `10/hour`).
7. Deploy.

### Frontend → Vercel (Free Tier)
1. Go to [Vercel](https://vercel.com) > Add New Project.
2. Connect repo.
3. Framework Preset: Other. Root Directory: `frontend`. Output Directory: `.`.
4. Edit `frontend/index.html` script block or set `window.ROADMAP_API_URL` to your Render URL.
5. Deploy.

## 💰 Cost Controls
- **Rate Limit**: Default 10 requests / IP / hour (configurable).
- **Timeouts & Caps**: 120s timeout, max tokens enforced on Groq calls.
- **Loops**: Self-check revision is hard-capped at 1 loop to prevent infinite LLM generation.



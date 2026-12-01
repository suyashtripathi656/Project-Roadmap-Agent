# 🗺️ Project Roadmap Agent

An AI-powered web application that turns a project title and brief description into a structured, phase-by-phase software development roadmap—complete with interactive **Counter-MCQ clarification**, live **web research**, automated **self-checking**, and a post-roadmap **Doubt Assistant**.

## 🔗 Live Demo

👉 **[Try Project Roadmap Agent Live on Vercel](https://project-roadmap-agent.vercel.app/)**

---

## ✨ Key Features

- **Input Validation & Parsing:** Validates project title and description before starting the planning pipeline.
- **Interactive Counter-MCQ Clarification:** Automatically detects vague or incomplete project descriptions and asks up to 8 targeted multiple-choice questions in the UI (including a fallback `"Not sure, you decide"` option) before generating the roadmap.
- **Project Classification & Metadata Extraction:** Classifies the project domain (e.g., `web_app`, `ml_pipeline`, `api_service`, `mobile_app`, `cli_tool`, `security_tool`) and infers skill level, estimated timeline, tech stack hints, and deployment target.
- **Live Web Research:** Uses **DuckDuckGo** web search at runtime to gather up-to-date frameworks, libraries, testing tools, and CI/CD/deployment best practices.
- **Structured Phase-by-Phase Decomposition:** Produces a recommended tech stack and ordered phases with concrete tasks, descriptions, hour estimates, phase dependencies, and key resource links.
- **Automated Self-Check Loop:** Reviews the draft roadmap for missing phases (setup, core implementation, testing, documentation, CI/CD, security), dependency order, and realistic estimates, with up to 1 automatic revision loop.
- **Real-Time SSE Progress & JSON Export:** Streams step-by-step agent progress to the browser using Server-Sent Events (SSE) and lets users copy the full roadmap JSON in one click.
- **Post-Roadmap Doubt Assistant:** Appears at the end of every completed roadmap so users can ask follow-up questions grounded in their project context, generated phases, and recent conversation history.
- **Resilience & Safeguards:** Uses primary + fallback Groq models, SlowAPI per-IP rate limiting, request timeouts, and server-side API key isolation.

---

## 🧠 System Architecture

```mermaid
graph LR
    subgraph "Vercel (Frontend)"
        FE["HTML / CSS / Vanilla JS<br/>Input · Counter-MCQ · Roadmap UI · Doubt Chat"]
    end

    subgraph "Render (Backend — FastAPI)"
        API["FastAPI + SlowAPI Rate Limiter"]
        LG["LangGraph Agent Pipeline"]
        DA["Doubt Assistant (/api/doubt)"]
    end

    subgraph "AI & External Tools"
        GROQ["Groq LLMs<br/>(Primary + Fallback)"]
        WS["DuckDuckGo Web Search"]
    end

    FE -- "POST /api/generate (SSE)" --> API
    FE -- "POST /api/doubt (JSON)" --> API
    API --> LG
    API --> DA
    LG --> GROQ
    LG --> WS
    DA --> GROQ
```

### Agent Workflow
1. **Parse Input (`parse_input`):** Normalizes and validates the project title and description.
2. **Clarify (`clarify`):** Evaluates whether the scope is clear; if needed, pauses to return interactive MCQ options to the user and resumes once answered.
3. **Classify (`classify_project`):** Determines the project category and extracts planning metadata.
4. **Research (`research`):** Runs targeted DuckDuckGo searches for current tools and deployment/testing best practices.
5. **Decompose (`decompose`):** Builds the structured JSON roadmap with tech stack, phases, tasks, hours, dependencies, and resources.
6. **Self-Check (`self_check`):** Audits the draft for gaps or unrealistic estimates and triggers at most one revision pass if needed.
7. **Format Output (`format_output`):** Formats the final roadmap JSON and Markdown and streams completion to the frontend.
8. **Doubt Assistant (`answer_doubt`):** Handles follow-up Q&A after roadmap completion using the project context, generated roadmap, and recent chat history.

---

## 🛠️ Tech Stack

| Layer | Technologies | Purpose |
|---|---|---|
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (ES Modules) | Dark-glass responsive UI, Counter-MCQ flow, SSE progress stepper, phase accordions, and Doubt Assistant chat |
| **Backend API** | Python 3.11, FastAPI, Uvicorn, Pydantic | REST & SSE endpoints (`/api/generate`, `/api/doubt`, `/api/health`) and request validation |
| **Agent Orchestration** | LangGraph, LangChain Core | Stateful multi-node roadmap pipeline with conditional routing |
| **LLM Inference** | Groq API (`langchain-groq`) | Fast inference with automatic fallback (`openai/gpt-oss-120b` → `openai/gpt-oss-20b`) |
| **Web Search** | DuckDuckGo Search (`duckduckgo-search`, `langchain-community`) | Live tool & best-practice research |
| **Security & Limits** | `python-dotenv`, SlowAPI, FastAPI CORS | Server-side `.env` key isolation, per-IP rate limiting, and origin control |
| **Testing** | Pytest, HTTPX | Unit and API endpoint verification |
| **Deployment** | Vercel, Render, GitHub | Static frontend hosting, cloud backend hosting (`render.yaml`), and automated CI/deploys |

---

## 📁 Folder Structure

```text
Project Roadmap Agent/
├── backend/
│   ├── agent/
│   │   ├── nodes/
│   │   │   ├── parse.py          # Input validation & state initialization
│   │   │   ├── clarify.py        # Counter-MCQ ambiguity detection
│   │   │   ├── classify.py       # Project type & metadata extraction
│   │   │   ├── research.py       # Targeted DuckDuckGo web research
│   │   │   ├── decompose.py      # Phase & task roadmap generation
│   │   │   ├── self_check.py     # Gap review & 1-loop revision gate
│   │   │   └── output.py         # Markdown/JSON output formatting
│   │   ├── doubt_assistant.py    # Post-roadmap Q&A assistant
│   │   ├── graph.py              # LangGraph state machine definition
│   │   ├── llm.py                # Groq LLM factory with fallback retry
│   │   └── state.py              # Shared TypedDict agent state
│   ├── api/
│   │   ├── main.py               # FastAPI app, CORS, and rate limiter setup
│   │   ├── rate_limiter.py       # SlowAPI limiter configuration
│   │   └── routes.py             # /api/generate, /api/doubt, /api/health
│   ├── tools/
│   │   └── web_search.py         # DuckDuckGo search wrapper
│   ├── tests/
│   │   ├── sample_inputs.py      # Sample project prompts
│   │   ├── test_api.py           # API endpoint tests
│   │   └── test_nodes.py         # Unit tests for agent nodes & doubt assistant
│   └── requirements.txt          # Python dependencies
├── frontend/
│   ├── css/
│   │   └── style.css             # Dark theme, glassmorphism & chat styles
│   ├── js/
│   │   ├── api.js                # SSE stream parser & /api/doubt client
│   │   ├── app.js                # UI state machine, MCQ flow & Doubt chat logic
│   │   └── render.js             # Phase accordion renderer & safe message formatter
│   └── index.html                # Main single-page application
├── README.md                     # Project documentation
└── render.yaml                   # Render backend deployment blueprint
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/generate` | Streams roadmap generation progress, Counter-MCQ questions, and final roadmap via SSE |
| `POST` | `/api/doubt` | Answers follow-up questions grounded in the completed roadmap and recent chat history |
| `GET` | `/api/health` | Health check endpoint returning service status |

---

## 🛡️ Cost & Safety Controls

- **Server-Side Key Isolation:** All Groq API keys are stored strictly on the backend and never exposed to the frontend.
- **Rate Limiting:** SlowAPI limits requests per IP on both roadmap generation and Doubt Assistant endpoints.
- **Bounded Execution:** Request timeouts, per-call `max_tokens` caps, truncated history windows, and a hard cap of 1 self-check revision loop prevent runaway LLM usage.

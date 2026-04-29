# 🤖 Autonomous Multi-Agent Deep Research System

![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green?style=for-the-badge&logo=fastapi)
![React](https://img.shields.io/badge/React-Frontend-blue?style=for-the-badge&logo=react)
![FAISS](https://img.shields.io/badge/VectorDB-FAISS-orange?style=for-the-badge)
![Redis](https://img.shields.io/badge/Memory-Redis-red?style=for-the-badge&logo=redis)
![Docker](https://img.shields.io/badge/Container-Docker-blue?style=for-the-badge&logo=docker)

---

## 🎯 Overview

A production-grade FastAPI + React project for deep research workflows: planning, parallel web/RAG retrieval, memory, synthesis, evaluation, streaming updates, and sources.

The default configuration runs end-to-end with mocked LLM and web search plus local vector search, so you can start it without paid API keys. Add provider keys in `.env` to use OpenAI/SerpAPI.


## 📸 Demo

![Demo1](https://github.com/user-attachments/assets/244d98d5-034d-48ba-ab79-83ca3db82d59)
![Demo2](https://github.com/user-attachments/assets/d5d00050-41c3-467c-84cc-03e3b098631a)
![Demo3](https://github.com/user-attachments/assets/5b3a2ece-5b7d-4f05-9cf9-92aa8a9ee10c)
![Demo4](https://github.com/user-attachments/assets/366fdbe8-b00e-4c6d-a175-22f74bc6bd64)
![Demo5](https://github.com/user-attachments/assets/5ca77389-fcdb-427e-ad75-fa0b1a0c3b91)
![Demo6](https://github.com/user-attachments/assets/bd32ef57-f539-44db-8f32-ca626e8df95f)


## 🧠 Core Capabilities

- 🧩 Multi-agent orchestration (Planner, Researcher, Retriever, Synthesizer)
- ⚡ Parallel execution with `asyncio`
- 🔍 Hybrid Retrieval (Web + FAISS + Memory)
- 🧠 Short-term (Redis) + Long-term (Vector DB) memory
- 📊 Evaluation metrics (latency, relevance, hallucination risk)
- 📡 Streaming responses (SSE)
- 🧪 Fully testable & modular architecture


## 🏗 High-Level Design

### System Architecture

```text
                         ┌────────────────────────┐
                         │        React UI        │
                         │ Chat, Uploads, Sources │
                         │ Steps, Metrics         │
                         └───────────┬────────────┘
                                     │ HTTP / SSE
                                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                         FastAPI API Layer                        │
│  POST /query   POST /query/stream   POST /documents/load         │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Research Orchestrator                        │
│  Coordinates planning, parallel execution, synthesis, memory,    │
│  evaluation, logging, and final response assembly.               │
└──────────────┬──────────────────────────────┬───────────────────┘
               │                              │
               ▼                              ▼
┌─────────────────────────────┐   ┌───────────────────────────────┐
│        Agent Layer          │   │       Retrieval / Memory       │
│ PlannerAgent                │   │ FAISS vector store             │
│ ResearchAgent               │   │ Redis short-term memory        │
│ RetrieverAgent              │   │ Long-term vector memory        │
│ SynthesizerAgent            │   │ Uploaded document chunks       │
│ ToolAgent                   │   └───────────────────────────────┘
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Provider / Tool Layer                        │
│ OpenAI / Gemini / Claude   Embeddings   SerpAPI / Mock Search    │
└─────────────────────────────────────────────────────────────────┘
```

### 🔄 Query Execution Flow

```text
1. User submits query from React UI
             │
             ▼
2. FastAPI validates { query, user_id }
             │
             ▼
3. Orchestrator stores user message in short-term memory
             │
             ▼
4. PlannerAgent decomposes query into subtasks
             │
             ▼
5. Parallel execution with asyncio.gather
       ┌───────────────┴────────────────┐
       ▼                                ▼
   ResearchAgent                    RetrieverAgent
   Web/mock search                  FAISS + long-term memory
       │                                │
       └───────────────┬────────────────┘
                       ▼
6. SynthesizerAgent combines query, plan, history, sources, context
                       │
                       ▼
7. Evaluation computes latency, relevance, precision, hallucination risk
                       │
                       ▼
8. Response returns answer, sources, steps, and metrics
```

### 📚 RAG And Memory Flow

```text
Document Upload
      │
      ▼
PDF/Text Loader
      │
      ▼
Text Chunking
      │
      ▼
Embedding Provider
      │
      ▼
FAISS Vector Store
      │
      ▼
Retrieved later by RetrieverAgent


Conversation
      │
      ├── Short-term memory: Redis conversation history
      │
      └── Long-term memory: past Q&A embedded into FAISS
```

### 🤖 Agent Responsibilities

```text
PlannerAgent
  Breaks a broad query into focused subtasks.

ToolAgent
  Owns external tool calls such as web search.

ResearchAgent
  Runs web search across planner subtasks and deduplicates sources.

RetrieverAgent
  Performs vector search over uploaded docs, seed knowledge, and long-term memory.

SynthesizerAgent
  Combines query, plan, memory, retrieved context, and web sources into a final answer.

ResearchOrchestrator
  Controls the full workflow and owns async execution, memory writes, and metrics.
```

## 🧩 Detailed Project Structure

```text
.
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── planner.py
│   │   ├── research.py
│   │   ├── retriever.py
│   │   ├── synthesizer.py
│   │   └── tool.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── logging.py
│   │   └── schemas.py
│   ├── embeddings/
│   │   ├── __init__.py
│   │   └── provider.py
│   ├── evaluation/
│   │   ├── __init__.py
│   │   └── metrics.py
│   ├── executor/
│   │   ├── __init__.py
│   │   └── async_utils.py
│   ├── llm/
│   │   ├── __init__.py
│   │   └── providers.py
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── redis_memory.py
│   │   └── vector_memory.py
│   ├── orchestrator/
│   │   ├── __init__.py
│   │   └── engine.py
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── document_loader.py
│   │   └── web_search.py
│   ├── vectorstore/
│   │   ├── __init__.py
│   │   └── faiss_store.py
│   └── main.py
├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── index.html
│   ├── package.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   └── vite.config.js
├── tests/
│   └── test_smoke.py
├── data/
│   └── .gitkeep
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
└── PERSONAL_README.md
```

## ⚙️ Setup

```bash
cp .env.example .env
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

For the UI:

```bash
cd frontend
npm install
```

If `npm` is not installed on Windows, you can run the React UI through Docker instead. See "Run the UI with Docker" below.

## 🚀 Run Locally

Start Redis if you want short-term memory persistence. Without Redis, the app falls back to in-process memory.

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On Windows, this equivalent command avoids PATH issues:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Leave that terminal open. The backend is now running at:

```text
http://127.0.0.1:8000
```

Check it:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

In another terminal:

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173`.

## ⚙️ Run the UI with Docker

Use this when Node/npm is available through Docker but not installed on Windows.

First, start the backend in one PowerShell window:

```powershell
cd "C:\Users\USER\Desktop\AI Project 2"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Then start the frontend in a second PowerShell window:

```powershell
cd "C:\Users\USER\Desktop\AI Project 2"

$frontend = (Resolve-Path .\frontend).Path

docker run -it --rm `
  --mount "type=bind,source=$frontend,target=/app" `
  -w /app `
  -p 5173:5173 `
  -e VITE_BACKEND_URL=http://host.docker.internal:8000 `
  node:24-slim `
  sh -c "npm install && npm run dev -- --host 0.0.0.0"
```

Open:

```text
http://localhost:5173
```

Do not run Windows paths such as `C:\Users\...` from inside the container shell. Mount the folder as shown above, then run commands from `/app`.

### Port Already in Use?

If startup fails with:

```text
[WinError 10048] only one usage of each socket address is normally permitted
```

Port `8000` is already occupied. Either use a different port:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Or free port `8000`:

```powershell
netstat -ano | findstr :8000
taskkill /PID <actual_pid_from_netstat> /F
```

Replace `<actual_pid_from_netstat>` with the number at the far right of the `LISTENING` row. Do not type the angle brackets literally.

## 🐳 Docker

```bash
cp .env.example .env
docker compose up --build
```

## 🔌 Sample API Call

```bash
curl -X POST http://localhost:8000/query ^
  -H "Content-Type: application/json" ^
  -d "{\"query\":\"What are the latest best practices for production RAG systems?\",\"user_id\":\"demo-user\"}"
```

Streaming endpoint:

```bash
curl -N -X POST http://localhost:8000/query/stream ^
  -H "Content-Type: application/json" ^
  -d "{\"query\":\"Compare vector databases for enterprise RAG\",\"user_id\":\"demo-user\"}"
```

PowerShell version:

```powershell
$body = @{
  query = "What makes a production-grade RAG system reliable?"
  user_id = "demo-user"
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri http://127.0.0.1:8000/query `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

## ⚡ Provider Configuration

- `LLM_PROVIDER=mock|openai|gemini|claude`
- `EMBEDDING_PROVIDER=local|openai`
- `WEB_SEARCH_PROVIDER=mock|serpapi`
- `VECTOR_DB=faiss` by default, with placeholders for Pinecone configuration.

OpenAI, Gemini, Claude, and SerpAPI are implemented. The default mock mode is intentionally local and deterministic for development.

By default, `.env.example` uses:

```env
LLM_PROVIDER=mock
WEB_SEARCH_PROVIDER=mock
```

Mock mode proves the orchestration works, but the final answer will look like a local demo response rather than a polished LLM answer. To use a real model, set one provider and restart the backend:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4.1-mini
```

or:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-pro
```

or:

```env
LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_api_key_here
ANTHROPIC_MODEL=claude-sonnet-4-20250514
```

## 📊 Evaluation

Each response includes:

- latency by stage
- answer relevance score
- context precision estimate
- basic hallucination risk heuristic

## 📄 Document Loading

Use `POST /documents/load` with `multipart/form-data` and a `.txt` or `.pdf` file to add documents to long-term memory/RAG.

In the UI, upload a PDF/text file from the sidebar. The app indexes it into FAISS and shows a message with the number of chunks added. Uploading a document does not automatically summarize it; ask a follow-up question after upload, for example:

```text
Summarize the document I just uploaded and list the most important points.
```

or:

```text
Based on the uploaded document, what are the key implementation recommendations?
```

## 🧪 Tests

```bash
pytest
```

## ⭐ Support

If you like this project, give it a star ⭐

# Personal Runbook: Deep Research Agent App

This file is the quick-start and interview-prep version for my local machine.

## What This App Does

This is an Autonomous Multi-Agent Deep Research System. It takes a user question, breaks it into research subtasks, runs retrieval and web-search work in parallel, combines the evidence, and returns a structured answer with sources, intermediate agent steps, and evaluation metrics.

The system is similar in shape to a lightweight Perplexity or ChatGPT Deep Research workflow:

```text
User query
  -> PlannerAgent creates subtasks
  -> ResearchAgent runs web search through ToolAgent
  -> RetrieverAgent searches FAISS vector memory
  -> SynthesizerAgent writes final answer
  -> Evaluation computes latency, relevance, context precision, hallucination risk
```

By default, it uses mock LLM and mock web search so the whole app runs locally without paid API keys. For real LLM behavior, configure OpenAI, Gemini, or Claude in `.env`.

## My Exact Run Steps

Open two PowerShell windows.

### Terminal 1: Backend

```powershell
cd "C:\Users\USER\Desktop\AI Project 2"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Leave this terminal open.

### Terminal 2: Frontend Through Docker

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

Leave this terminal open too.

## Important URLs

Backend health check:

```text
http://127.0.0.1:8000/health
```

Backend Swagger API docs:

```text
http://127.0.0.1:8000/docs
```

Backend ReDoc docs:

```text
http://127.0.0.1:8000/redoc
```

Main query endpoint:

```text
POST http://127.0.0.1:8000/query
```

Streaming query endpoint:

```text
POST http://127.0.0.1:8000/query/stream
```

Document upload endpoint:

```text
POST http://127.0.0.1:8000/documents/load
```

Frontend app:

```text
http://localhost:5173/
```

## Sample Questions To Ask In The UI

```text
What makes a production-grade RAG system reliable, and how should I evaluate hallucination risk?
```

```text
Compare FAISS, Pinecone, and Weaviate for a multi-agent research assistant. Include tradeoffs, deployment concerns, and when each is best.
```

```text
Based on the uploaded document, what are the key implementation recommendations?
```

```text
Design the backend architecture for a Perplexity-style deep research assistant.
```

## UI Feature Guide

### Chat Box

Use this to ask research questions. The app sends the query to the backend streaming endpoint and displays the final answer in the chat.

### User ID Input

This controls the memory namespace. The backend stores short-term conversation history by `user_id`, so different IDs can have different conversation memory.

### Upload PDF Or Text

This uploads a `.pdf`, `.txt`, `.md`, or `.csv` file to the backend. The backend chunks the file, embeds each chunk, and stores it in FAISS. After upload, ask a question about the document.

Example:

```text
Summarize the document I just uploaded and list the most important points.
```

### Agent Steps Panel

Shows intermediate execution traces:

- `PlannerAgent`: how the query was decomposed
- `ResearchAgent`: web/mock-search work and source count
- `RetrieverAgent`: vector search results from FAISS and long-term memory
- `SynthesizerAgent`: final answer generation stage

This is useful for debugging and for explaining agent orchestration in an interview.

### Sources Panel

Shows web, uploaded, seed, or memory sources used by the system. These sources are passed into the synthesizer so the answer can be grounded.

### Evaluation Panel

Shows basic quality and observability metrics:

- `Latency`: total request time
- `Relevance`: cosine similarity between query and answer
- `Precision`: rough overlap between answer terms and retrieved context
- `Risk`: low, medium, or high hallucination risk based on simple heuristics

## Backend Tech Stack

### FastAPI

Used for the API layer because it is async-native, fast, type-friendly, and has automatic Swagger docs.

### Pydantic

Used for request/response schemas and settings validation. It keeps the API contract explicit.

### asyncio

Used for concurrent execution. Research and retrieval can run in parallel with `asyncio.gather`.

### aiohttp

Used for async HTTP calls to external APIs such as SerpAPI, Gemini, and Claude.

### FAISS

Used as the default vector database because it is local, fast, free, and easy to run in development.

### Redis

Used for short-term memory. If Redis is unavailable, the app falls back to in-process memory.

### OpenAI/Gemini/Claude Provider Abstraction

The LLM provider layer allows switching model providers through `.env` without rewriting the agent system.

### SerpAPI Or Mock Search

SerpAPI can provide real web search. Mock search keeps local development simple and keyless.

### Docker

Used for reproducible deployment and for running the frontend Node environment without installing Node directly on Windows.

## Frontend Tech Stack

### React

Used for the chat UI because it is component-based and well suited for interactive state: messages, sources, steps, uploads, and metrics.

### Vite

Used as the frontend dev server because it starts quickly and has simple proxy support.

### Tailwind CSS

Used for fast, consistent styling without creating a large CSS architecture.

### lucide-react

Used for clean UI icons.

## API Request Shape

Request:

```json
{
  "query": "What makes production RAG reliable?",
  "user_id": "demo-user"
}
```

Response includes:

```json
{
  "query": "...",
  "answer": "...",
  "subtasks": ["..."],
  "sources": ["..."],
  "intermediate_steps": ["..."],
  "metrics": {
    "latency_ms": 123,
    "answer_relevance": 0.8,
    "context_precision": 0.7,
    "hallucination_risk": "low"
  }
}
```

## Interview Questions And Answers

### 1. What problem does this project solve?

It solves deep research over user queries by combining agent planning, retrieval-augmented generation, web search, memory, async execution, and evaluation. Instead of sending one prompt directly to an LLM, it decomposes the query, gathers evidence, retrieves local memory/documents, synthesizes an answer, and returns sources plus traces.

### 2. Why use multiple agents instead of one chain?

Separate agents make responsibilities clearer:

- Planner handles decomposition
- ToolAgent isolates tools
- ResearchAgent gathers external information
- RetrieverAgent handles vector search
- SynthesizerAgent writes the final answer

This improves maintainability, observability, and testability.

### 3. How does async execution help?

Web search and vector retrieval are independent I/O-bound tasks. Running them with `asyncio.gather` reduces total latency because the system waits for both concurrently instead of sequentially.

### 4. What is RAG?

RAG means Retrieval-Augmented Generation. The system retrieves relevant external context before generation, then injects that context into the final synthesis prompt. This helps reduce hallucinations and makes answers more source-grounded.

### 5. Why FAISS?

FAISS is lightweight, local, and fast for similarity search. It is good for development and small-to-medium deployments. For managed production scale, Pinecone, Weaviate, Qdrant, or another hosted vector DB could be used.

### 6. What is stored in Redis?

Redis stores short-term conversation history by `user_id`. That lets the system remember recent turns without bloating the vector database.

### 7. What is long-term memory?

Long-term memory stores past Q&A and uploaded document chunks in the vector store. Future questions can retrieve semantically similar memories.

### 8. How does document upload work?

The backend receives a PDF/text file, extracts text, chunks it, embeds each chunk, stores vectors in FAISS, and keeps metadata like title and source type. Future queries retrieve those chunks.

### 9. How is hallucination risk evaluated?

The current implementation uses simple heuristics:

- No sources means higher risk
- Low answer/context term overlap means higher risk
- Missing citations when sources exist is flagged

This is basic but useful as a starting point. A production system would add LLM-as-judge, claim extraction, citation verification, and golden-set evaluations.

### 10. What does answer relevance mean here?

It computes cosine similarity between the query embedding and answer embedding. It is a rough signal, not a perfect judge of correctness.

### 11. What does context precision mean here?

It estimates how much of the answer overlaps with retrieved context terms. It helps detect answers that drift away from retrieved evidence.

### 12. Why use provider abstraction for LLMs?

Provider abstraction avoids hard-coding one model vendor. The app can switch between mock, OpenAI, Gemini, and Claude through config. This is better for portability, cost control, and fallback strategies.

### 13. Why does the default answer say it is using mock mode?

Because `.env.example` defaults to `LLM_PROVIDER=mock`. Mock mode is useful for local demos without API keys, but real reasoning requires a real model provider.

### 14. How would you make this production-ready?

I would add:

- Real provider credentials through a secrets manager
- Stronger retries and circuit breakers
- Persistent Redis and managed vector DB
- Reranking
- Better document metadata and access control
- Authentication and rate limiting
- Streaming token-by-token output
- OpenTelemetry traces
- CI/CD with tests and linting
- Golden-set RAG evaluations
- Claim-level citation verification

### 15. How do you prevent hallucinations?

You cannot fully prevent hallucinations, but you can reduce and detect them:

- Retrieve high-quality context
- Use citations
- Force the model to answer only from context
- Detect unsupported claims
- Refuse when evidence is weak
- Evaluate with ground-truth datasets
- Monitor production feedback

### 16. Why separate short-term and long-term memory?

Short-term memory is recent conversational context and should expire. Long-term memory is semantic knowledge that can be retrieved later. Separating them prevents prompt bloat and keeps memory behavior predictable.

### 17. What is the orchestrator responsible for?

The orchestrator coordinates the entire workflow:

```text
query -> planning -> parallel research/retrieval -> synthesis -> evaluation -> memory write
```

It is the central control plane.

### 18. How would you improve retrieval quality?

I would add:

- Better chunking strategies
- Metadata filters
- Hybrid search with BM25 plus vectors
- Cross-encoder reranking
- Query rewriting
- Multi-query retrieval
- Deduplication
- Source freshness scoring

### 19. What is the difference between ResearchAgent and RetrieverAgent?

ResearchAgent gets external information through web search. RetrieverAgent searches internal vector memory and uploaded documents. One is external discovery, the other is internal semantic recall.

### 20. Why show intermediate steps in the UI?

Intermediate steps make the system explainable. They help users and developers see what the agents did, what sources were found, and where latency was spent.

### 21. What would you say if asked about scalability?

The current app is a local reference implementation. To scale it, I would run FastAPI behind a production ASGI server, use managed Redis, use a managed vector DB, move long-running research jobs to a queue, add horizontal workers, enforce rate limits, and add distributed tracing.

### 22. What are the current limitations?

Current limitations:

- Mock mode is not real LLM reasoning
- Mock search is not live internet search
- FAISS storage is local
- Evaluation metrics are heuristic
- No authentication
- No access control around uploaded documents
- No production queue for long-running jobs

### 23. How do you enable real LLM output?

Edit `.env`:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4.1-mini
```

Then restart the backend.

### 24. How do you enable real web search?

Edit `.env`:

```env
WEB_SEARCH_PROVIDER=serpapi
SERPAPI_API_KEY=your_key
```

Then restart the backend.

### 25. How would you explain this project in one minute?

This is a FastAPI and React deep research assistant that uses a multi-agent architecture. A planner decomposes the user query, research and retrieval run concurrently, FAISS provides local RAG over uploaded documents and memory, Redis handles short-term conversation history, and a synthesizer produces a grounded final answer with sources. The UI shows chat, sources, intermediate agent traces, and evaluation metrics. It is configurable for OpenAI, Gemini, Claude, and SerpAPI, while also supporting local mock mode for demos.

## Common Troubleshooting

### Port 8000 Is Already In Use

Use another port:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Or find and kill the process:

```powershell
netstat -ano | findstr :8000
taskkill /PID actual_pid_here /F
```

### Docker Mount Error

Do not use:

```powershell
--mount type=bind,source="${PWD}\frontend",target=/app
```

Use:

```powershell
$frontend = (Resolve-Path .\frontend).Path
--mount "type=bind,source=$frontend,target=/app"
```

### UI Upload Looks Like Nothing Happened

The UI now shows an indexing message. If it still looks stale, restart the frontend Docker command so Vite reloads the latest code.

### Prompt Answer Looks Too Generic

Check `.env`. If `LLM_PROVIDER=mock`, the app is using local demo synthesis. Use OpenAI, Gemini, or Claude for real model output.


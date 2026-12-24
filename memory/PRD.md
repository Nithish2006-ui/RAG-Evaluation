# RAG Eval — Product Requirements Document

## Original Problem Statement
Build a Python package rag_eval/ with dual mode (Function Call + HTTP Client) for evaluating RAG systems. Include adapters, dataset management, RAGAS metric evaluation, threshold checking, CLI, GitHub Actions CI, and a React + FastAPI monitoring dashboard.

## Architecture
- **rag_eval/ Python package**: Standalone CLI tool with adapters, evaluator, reporter, thresholds
- **Backend**: FastAPI (server.py) with MongoDB for eval runs, datasets, config
- **Frontend**: React dashboard with Shadcn UI, Recharts, Phosphor icons
- **Tests**: pytest unit tests (21 passing) + integration test with ChromaDB

## User Personas
- **ML Engineers**: Run CLI evaluations on RAG pipelines, integrate into CI/CD
- **Platform Engineers**: Monitor eval runs via dashboard, configure thresholds
- **QA Engineers**: Upload datasets, review per-question breakdowns

## Core Requirements (Static)
- [x] RAGAdapter ABC with FunctionAdapter and HTTPAdapter
- [x] Dataset loading and auto-generation via GPT-4o
- [x] RAGAS metrics: faithfulness, answer_relevancy, context_recall, context_precision
- [x] LLM-as-judge fallback when RAGAS fails
- [x] Threshold checking with configurable YAML
- [x] CLI entrypoint (python -m rag_eval)
- [x] LangSmith integration (optional, with flag)
- [x] GitHub Actions workflow for PR checks
- [x] React monitoring dashboard
- [x] ChromaDB integration test

## What's Been Implemented (2026-04-26)
- Full rag_eval/ Python package (7 modules)
- FastAPI backend with 11 API endpoints
- React dashboard with 5 pages (Dashboard, Eval Runs, Detail, Datasets, Config)
- 21 passing unit tests + 12 API tests
- GitHub Actions workflow
- Sample data seeding
- README with flow diagram

## Prioritized Backlog
### P0 (Critical)
- All core features implemented

### P1 (Important)
- Real ChromaDB integration test with OpenAI key
- LangSmith experiment push verification
- File upload for datasets (vs JSON paste)
- Real-time WebSocket progress for running evaluations

### P2 (Nice to Have)
- Export eval reports as PDF
- Diff view between two eval runs
- Kubernetes pipeline integration
- Regression suite automation
- Email/Slack notifications on eval failures

## Next Tasks
1. Integration test with actual OpenAI key
2. Dataset file upload (drag & drop)
3. WebSocket for real-time eval progress
4. Kubernetes pipeline integration (user mentioned future plan)

## Update (2026-04-26 — Demo RAG Pipeline)
- Added `demo_rag/` package with 8 knowledge-base documents
- LangChain RetrievalQA + ChromaDB + GPT-4o chain (with keyword-search fallback)
- Backend endpoints: POST /api/demo/query, GET /api/demo/status, POST /api/demo/seed-dataset
- Frontend Demo RAG page with interactive query, eval launcher, CLI equivalent display
- 17/17 backend tests passing, all frontend flows verified

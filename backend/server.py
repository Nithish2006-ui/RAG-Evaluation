from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import json
import asyncio
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ------- Pydantic Models -------

class EvalRunCreate(BaseModel):
    name: str = ""
    mode: str = "http"
    target_url: str = ""
    api_key: str = ""
    module_path: str = ""
    attr_name: str = ""
    dataset_id: str = ""
    config: dict = Field(default_factory=lambda: {
        "faithfulness_min": 0.85,
        "answer_relevancy_min": 0.80,
        "context_recall_min": 0.75,
        "context_precision_min": 0.75,
        "hallucination_rate_max": 0.15,
    })

class DatasetCreate(BaseModel):
    name: str
    items: list[dict]

class ThresholdConfig(BaseModel):
    faithfulness_min: float = 0.85
    answer_relevancy_min: float = 0.80
    context_recall_min: float = 0.75
    context_precision_min: float = 0.75
    hallucination_rate_max: float = 0.15

# ------- Helper: Run evaluation in background -------

async def run_evaluation_task(run_id: str, run_doc: dict):
    """Run the evaluation in background and update MongoDB."""
    import sys
    sys.path.insert(0, str(ROOT_DIR.parent))

    try:
        from rag_eval.adapters import HTTPAdapter, FunctionAdapter, load_adapter_from_module
        from rag_eval.evaluator import evaluate
        from rag_eval.thresholds import check

        mode = run_doc["mode"]
        config = run_doc.get("config", {})

        # Build adapter
        if mode == "http":
            adapter = HTTPAdapter(
                base_url=run_doc["target_url"],
                api_key=run_doc.get("api_key", ""),
            )
            adapter._mode = "http"
            adapter._target = run_doc["target_url"]
        else:
            adapter = load_adapter_from_module(run_doc["module_path"], run_doc["attr_name"])
            adapter._mode = "function"
            adapter._target = f"{run_doc['module_path']}.{run_doc['attr_name']}"

        # Load dataset from MongoDB
        dataset_doc = await db.datasets.find_one({"id": run_doc["dataset_id"]}, {"_id": 0})
        if not dataset_doc:
            await db.eval_runs.update_one(
                {"id": run_id},
                {"$set": {"status": "failed", "error": "Dataset not found", "completed_at": datetime.now(timezone.utc).isoformat()}}
            )
            return

        dataset_items = dataset_doc.get("items", [])

        # Run evaluation (this is sync, run in executor)
        loop = asyncio.get_event_loop()
        report = await loop.run_in_executor(
            None, lambda: evaluate(adapter, dataset_items, run_name=run_doc.get("name", ""), run_id=run_id)
        )

        # Check thresholds
        passed, failures = check(report, config)

        # Update MongoDB
        report_dict = report.to_dict()
        await db.eval_runs.update_one(
            {"id": run_id},
            {"$set": {
                "status": "completed",
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "metrics": {
                    "faithfulness": report.faithfulness,
                    "answer_relevancy": report.answer_relevancy,
                    "context_recall": report.context_recall,
                    "context_precision": report.context_precision,
                    "hallucination_rate": report.hallucination_rate,
                },
                "passed": passed,
                "failures": failures,
                "details": [
                    {
                        "question": d.question,
                        "ground_truth": d.ground_truth,
                        "answer": d.answer,
                        "contexts": d.contexts,
                        "faithfulness": d.faithfulness,
                        "answer_relevancy": d.answer_relevancy,
                        "context_recall": d.context_recall,
                        "context_precision": d.context_precision,
                    }
                    for d in report.details
                ],
                "total_questions": report.total_questions,
            }}
        )
        logger.info(f"Evaluation {run_id} completed. Passed: {passed}")

    except Exception as e:
        logger.error(f"Evaluation {run_id} failed: {e}")
        await db.eval_runs.update_one(
            {"id": run_id},
            {"$set": {"status": "failed", "error": str(e), "completed_at": datetime.now(timezone.utc).isoformat()}}
        )


# ------- API Routes -------

@api_router.get("/")
async def root():
    return {"message": "RAG Eval API"}

# ---- Eval Runs ----

@api_router.get("/eval-runs")
async def list_eval_runs():
    runs = await db.eval_runs.find({}, {"_id": 0}).sort("started_at", -1).to_list(100)
    return runs

@api_router.get("/eval-runs/{run_id}")
async def get_eval_run(run_id: str):
    run = await db.eval_runs.find_one({"id": run_id}, {"_id": 0})
    if not run:
        raise HTTPException(status_code=404, detail="Eval run not found")
    return run

@api_router.post("/eval-runs")
async def create_eval_run(payload: EvalRunCreate, background_tasks: BackgroundTasks):
    run_id = str(uuid.uuid4())
    name = payload.name or f"eval-{run_id[:8]}"

    run_doc = {
        "id": run_id,
        "name": name,
        "mode": payload.mode,
        "target_url": payload.target_url,
        "api_key": payload.api_key,
        "module_path": payload.module_path,
        "attr_name": payload.attr_name,
        "dataset_id": payload.dataset_id,
        "config": payload.config,
        "status": "running",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
        "metrics": None,
        "passed": None,
        "failures": [],
        "details": [],
        "total_questions": 0,
        "error": None,
    }
    await db.eval_runs.insert_one(dict(run_doc))

    background_tasks.add_task(run_evaluation_task, run_id, run_doc)
    return {"id": run_id, "name": name, "status": "running"}

@api_router.delete("/eval-runs/{run_id}")
async def delete_eval_run(run_id: str):
    result = await db.eval_runs.delete_one({"id": run_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Eval run not found")
    return {"deleted": True}

# ---- Datasets ----

@api_router.get("/datasets")
async def list_datasets():
    datasets = await db.datasets.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return datasets

@api_router.get("/datasets/{dataset_id}")
async def get_dataset(dataset_id: str):
    ds = await db.datasets.find_one({"id": dataset_id}, {"_id": 0})
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return ds

@api_router.post("/datasets")
async def create_dataset(payload: DatasetCreate):
    dataset_id = str(uuid.uuid4())
    doc = {
        "id": dataset_id,
        "name": payload.name,
        "items": payload.items,
        "count": len(payload.items),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.datasets.insert_one(doc)
    return {"id": dataset_id, "name": payload.name, "count": len(payload.items)}

@api_router.delete("/datasets/{dataset_id}")
async def delete_dataset(dataset_id: str):
    result = await db.datasets.delete_one({"id": dataset_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {"deleted": True}

# ---- Threshold Config ----

@api_router.get("/config")
async def get_config():
    config = await db.config.find_one({"type": "thresholds"}, {"_id": 0})
    if not config:
        default = {
            "type": "thresholds",
            "faithfulness_min": 0.85,
            "answer_relevancy_min": 0.80,
            "context_recall_min": 0.75,
            "context_precision_min": 0.75,
            "hallucination_rate_max": 0.15,
        }
        await db.config.insert_one(dict(default))
        return {k: v for k, v in default.items() if k != "type"}
    return {k: v for k, v in config.items() if k != "type" and k != "_id"}

@api_router.put("/config")
async def update_config(payload: ThresholdConfig):
    doc = payload.model_dump()
    doc["type"] = "thresholds"
    await db.config.update_one(
        {"type": "thresholds"},
        {"$set": doc},
        upsert=True,
    )
    return {k: v for k, v in doc.items() if k != "type"}

# ---- Stats ----

@api_router.get("/stats")
async def get_stats():
    total_runs = await db.eval_runs.count_documents({})
    completed_runs = await db.eval_runs.count_documents({"status": "completed"})
    passed_runs = await db.eval_runs.count_documents({"passed": True})
    failed_runs = await db.eval_runs.count_documents({"passed": False})
    total_datasets = await db.datasets.count_documents({})

    # Avg metrics from completed runs
    pipeline = [
        {"$match": {"status": "completed", "metrics": {"$ne": None}}},
        {"$group": {
            "_id": None,
            "avg_faithfulness": {"$avg": "$metrics.faithfulness"},
            "avg_relevancy": {"$avg": "$metrics.answer_relevancy"},
            "avg_recall": {"$avg": "$metrics.context_recall"},
            "avg_precision": {"$avg": "$metrics.context_precision"},
        }},
    ]
    cursor = db.eval_runs.aggregate(pipeline)
    agg = await cursor.to_list(1)
    avg_metrics = agg[0] if agg else {
        "avg_faithfulness": 0,
        "avg_relevancy": 0,
        "avg_recall": 0,
        "avg_precision": 0,
    }
    avg_metrics.pop("_id", None)

    # Recent runs for chart
    recent_runs = await db.eval_runs.find(
        {"status": "completed"},
        {"_id": 0, "id": 1, "name": 1, "passed": 1, "metrics": 1, "completed_at": 1}
    ).sort("completed_at", -1).to_list(20)

    return {
        "total_runs": total_runs,
        "completed_runs": completed_runs,
        "passed_runs": passed_runs,
        "failed_runs": failed_runs,
        "total_datasets": total_datasets,
        "avg_metrics": avg_metrics,
        "recent_runs": recent_runs,
    }

# ---- Seed sample dataset ----

@api_router.post("/seed")
async def seed_sample_data():
    """Seed sample dataset and a demo eval run for dashboard preview."""
    existing = await db.datasets.find_one({"name": "RAG Basics (Sample)"}, {"_id": 0})
    if existing:
        return {"message": "Sample data already seeded", "dataset_id": existing["id"]}

    sample_items = [
        {"question": "What is retrieval-augmented generation (RAG)?", "ground_truth": "RAG combines information retrieval with text generation.", "relevant_contexts": ["RAG is a framework that enhances LLMs by retrieving relevant documents."]},
        {"question": "What are the main components of a RAG pipeline?", "ground_truth": "Document store, embedding model, retriever, and generator.", "relevant_contexts": ["A RAG pipeline consists of document store, embedding model, retriever, and language model."]},
        {"question": "How does vector similarity search work?", "ground_truth": "It converts text to vectors and finds nearest neighbors.", "relevant_contexts": ["Vector similarity search converts text into embeddings and finds closest vectors."]},
        {"question": "What is chunking in RAG?", "ground_truth": "Splitting documents into smaller pieces for better retrieval.", "relevant_contexts": ["Chunking splits large documents into smaller segments for retrieval."]},
        {"question": "What metrics evaluate RAG systems?", "ground_truth": "Faithfulness, relevancy, recall, precision, hallucination rate.", "relevant_contexts": ["Key metrics include faithfulness, answer relevancy, context recall, and context precision."]},
    ]
    dataset_id = str(uuid.uuid4())
    await db.datasets.insert_one({
        "id": dataset_id,
        "name": "RAG Basics (Sample)",
        "items": sample_items,
        "count": len(sample_items),
        "created_at": datetime.now(timezone.utc).isoformat(),
    })

    # Seed a demo completed eval run
    run_id = str(uuid.uuid4())
    import random
    demo_details = []
    for item in sample_items:
        demo_details.append({
            "question": item["question"],
            "ground_truth": item["ground_truth"],
            "answer": item["ground_truth"],
            "contexts": item["relevant_contexts"],
            "faithfulness": round(random.uniform(0.75, 0.98), 4),
            "answer_relevancy": round(random.uniform(0.70, 0.95), 4),
            "context_recall": round(random.uniform(0.65, 0.92), 4),
            "context_precision": round(random.uniform(0.70, 0.95), 4),
        })
    avg_f = sum(d["faithfulness"] for d in demo_details) / len(demo_details)
    avg_r = sum(d["answer_relevancy"] for d in demo_details) / len(demo_details)
    avg_cr = sum(d["context_recall"] for d in demo_details) / len(demo_details)
    avg_cp = sum(d["context_precision"] for d in demo_details) / len(demo_details)

    await db.eval_runs.insert_one({
        "id": run_id,
        "name": "Demo Eval Run",
        "mode": "http",
        "target_url": "https://demo-rag-service.example.com",
        "dataset_id": dataset_id,
        "config": {"faithfulness_min": 0.85, "answer_relevancy_min": 0.80, "context_recall_min": 0.75, "context_precision_min": 0.75, "hallucination_rate_max": 0.15},
        "status": "completed",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "metrics": {"faithfulness": round(avg_f, 4), "answer_relevancy": round(avg_r, 4), "context_recall": round(avg_cr, 4), "context_precision": round(avg_cp, 4), "hallucination_rate": round(1 - avg_f, 4)},
        "passed": avg_f >= 0.85 and avg_r >= 0.80 and avg_cr >= 0.75 and avg_cp >= 0.75,
        "failures": [],
        "details": demo_details,
        "total_questions": len(demo_details),
        "error": None,
    })

    # Seed a second demo run
    run_id2 = str(uuid.uuid4())
    demo_details2 = []
    for item in sample_items:
        demo_details2.append({
            "question": item["question"],
            "ground_truth": item["ground_truth"],
            "answer": "This is a somewhat inaccurate answer.",
            "contexts": item["relevant_contexts"],
            "faithfulness": round(random.uniform(0.50, 0.75), 4),
            "answer_relevancy": round(random.uniform(0.55, 0.78), 4),
            "context_recall": round(random.uniform(0.45, 0.70), 4),
            "context_precision": round(random.uniform(0.50, 0.72), 4),
        })
    avg_f2 = sum(d["faithfulness"] for d in demo_details2) / len(demo_details2)
    avg_r2 = sum(d["answer_relevancy"] for d in demo_details2) / len(demo_details2)
    avg_cr2 = sum(d["context_recall"] for d in demo_details2) / len(demo_details2)
    avg_cp2 = sum(d["context_precision"] for d in demo_details2) / len(demo_details2)

    await db.eval_runs.insert_one({
        "id": run_id2,
        "name": "Regression Check v2",
        "mode": "function",
        "target_url": "",
        "dataset_id": dataset_id,
        "config": {"faithfulness_min": 0.85, "answer_relevancy_min": 0.80, "context_recall_min": 0.75, "context_precision_min": 0.75, "hallucination_rate_max": 0.15},
        "status": "completed",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "metrics": {"faithfulness": round(avg_f2, 4), "answer_relevancy": round(avg_r2, 4), "context_recall": round(avg_cr2, 4), "context_precision": round(avg_cp2, 4), "hallucination_rate": round(1 - avg_f2, 4)},
        "passed": False,
        "failures": ["faithfulness below threshold", "context_recall below threshold"],
        "details": demo_details2,
        "total_questions": len(demo_details2),
        "error": None,
    })

    return {"message": "Sample data seeded", "dataset_id": dataset_id, "run_ids": [run_id, run_id2]}

# ---- Demo RAG Pipeline ----

class DemoQueryRequest(BaseModel):
    question: str

@api_router.post("/demo/query")
async def demo_query(payload: DemoQueryRequest):
    """Query the built-in demo RAG pipeline (ChromaDB + LangChain + GPT-4o)."""
    import sys
    sys.path.insert(0, str(ROOT_DIR.parent))
    try:
        loop = asyncio.get_event_loop()
        from demo_rag.chain import query as demo_chain_query
        result = await loop.run_in_executor(None, lambda: demo_chain_query(payload.question))
        return result
    except Exception as e:
        logger.error(f"Demo query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/demo/status")
async def demo_status():
    """Check if the demo RAG pipeline is available."""
    import sys
    sys.path.insert(0, str(ROOT_DIR.parent))
    api_key = os.environ.get("OPENAI_API_KEY")
    # Check actual chain state if it's been built
    try:
        from demo_rag.chain import _use_fallback
        actual_fallback = _use_fallback
    except ImportError:
        actual_fallback = not bool(api_key)
    
    llm_active = bool(api_key) and not actual_fallback
    mode = "LLM (GPT-4o + ChromaDB)" if llm_active else "Keyword Search (fallback)"
    return {
        "available": True,
        "llm_available": llm_active,
        "mode": mode,
        "documents": 8,
        "model": "gpt-4o" if llm_active else "keyword-search",
        "embeddings": "text-embedding-3-small" if llm_active else "none (fallback)",
        "vector_store": "ChromaDB (in-memory)" if llm_active else "keyword matching",
    }

@api_router.post("/demo/seed-dataset")
async def seed_demo_dataset():
    """Seed the demo RAG dataset into the datasets collection."""
    import sys
    sys.path.insert(0, str(ROOT_DIR.parent))
    from demo_rag.documents import DATASET

    existing = await db.datasets.find_one({"name": "Demo RAG Pipeline (8 docs)"}, {"_id": 0})
    if existing:
        return {"message": "Demo dataset already exists", "dataset_id": existing["id"]}

    dataset_id = str(uuid.uuid4())
    await db.datasets.insert_one(dict({
        "id": dataset_id,
        "name": "Demo RAG Pipeline (8 docs)",
        "items": DATASET,
        "count": len(DATASET),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }))
    return {"message": "Demo dataset seeded", "dataset_id": dataset_id, "count": len(DATASET)}

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

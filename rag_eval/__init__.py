"""
rag_eval — Agentic RAG Evaluation Pipeline (Dual Mode: Function Call + HTTP Client)
"""

from .adapters import RAGAdapter, FunctionAdapter, HTTPAdapter
from .dataset import load_dataset, generate_dataset
from .evaluator import evaluate, EvalReport
from .reporter import write_json_report, write_markdown_report, push_to_langsmith
from .thresholds import load_config, check

__all__ = [
    "RAGAdapter", "FunctionAdapter", "HTTPAdapter",
    "load_dataset", "generate_dataset",
    "evaluate", "EvalReport",
    "write_json_report", "write_markdown_report", "push_to_langsmith",
    "load_config", "check",
]

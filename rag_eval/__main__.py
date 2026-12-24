"""
__main__.py — CLI entrypoint for rag_eval.

Usage:
  python -m rag_eval --mode http --url https://my-rag.com --api-key $KEY --dataset ./dataset.json --config ./eval_config.yaml
  python -m rag_eval --mode function --module myapp.chain --attr rag_chain --dataset ./dataset.json --config ./eval_config.yaml
"""

import argparse
import sys
import logging

from .adapters import HTTPAdapter, load_adapter_from_module
from .dataset import load_dataset
from .evaluator import evaluate
from .reporter import write_json_report, write_markdown_report, push_to_langsmith
from .thresholds import load_config, check

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        prog="rag_eval",
        description="Agentic RAG Evaluation Pipeline — Dual Mode (Function Call + HTTP Client)",
    )
    parser.add_argument(
        "--mode", required=True, choices=["http", "function"],
        help="Evaluation mode: 'http' for HTTP API or 'function' for LangChain chain",
    )
    parser.add_argument("--url", help="Target URL for HTTP mode")
    parser.add_argument("--api-key", help="API key for HTTP mode Bearer auth")
    parser.add_argument("--module", help="Python module path for function mode (e.g., myapp.chain)")
    parser.add_argument("--attr", help="Attribute name in module for function mode (e.g., rag_chain)")
    parser.add_argument("--dataset", required=True, help="Path to dataset JSON file")
    parser.add_argument("--config", required=True, help="Path to eval_config.yaml")
    parser.add_argument("--name", default="", help="Name for this evaluation run")
    parser.add_argument("--output-dir", default=".", help="Directory for output files")
    parser.add_argument("--langsmith", action="store_true", help="Push results to LangSmith")
    parser.add_argument("--langsmith-project", default="rag-eval", help="LangSmith project name")

    args = parser.parse_args()

    # Build adapter
    if args.mode == "http":
        if not args.url:
            parser.error("--url is required for HTTP mode")
        adapter = HTTPAdapter(
            base_url=args.url,
            api_key=args.api_key or "",
            timeout=30,
        )
        adapter._mode = "http"
        adapter._target = args.url
    elif args.mode == "function":
        if not args.module or not args.attr:
            parser.error("--module and --attr are required for function mode")
        adapter = load_adapter_from_module(args.module, args.attr)
        adapter._mode = "function"
        adapter._target = f"{args.module}.{args.attr}"

    # Load dataset
    logger.info(f"Loading dataset from {args.dataset}")
    dataset = load_dataset(args.dataset)
    logger.info(f"Loaded {len(dataset)} questions")

    # Load config
    logger.info(f"Loading config from {args.config}")
    config = load_config(args.config)

    # Run evaluation
    logger.info("Starting evaluation...")
    report = evaluate(adapter, dataset, run_name=args.name)
    report.mode = args.mode
    report.target = adapter._target

    # Write reports
    import os
    json_path = os.path.join(args.output_dir, "eval_report.json")
    md_path = os.path.join(args.output_dir, "eval_summary.md")

    write_json_report(report, json_path)
    write_markdown_report(report, thresholds=config, path=md_path)

    # Push to LangSmith
    if args.langsmith:
        push_to_langsmith(report, project_name=args.langsmith_project)

    # Check thresholds
    passed, failures = check(report, config)

    logger.info(f"Evaluation complete. Passed: {passed}")
    if failures:
        logger.warning("Threshold failures:")
        for f in failures:
            logger.warning(f"  - {f}")

    # Exit code: 0 = pass, 1 = fail
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()

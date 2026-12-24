"""
reporter.py — Write evaluation reports (JSON, Markdown) and push to LangSmith.
"""

import json
import os
import logging

logger = logging.getLogger(__name__)


def write_json_report(report, path: str = "eval_report.json"):
    """Write EvalReport as JSON file."""
    data = report.to_dict()
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)
    logger.info(f"JSON report written to {path}")
    return path


def write_markdown_report(report, thresholds: dict | None = None, path: str = "eval_summary.md"):
    """Write EvalReport as a Markdown summary with a score table and pass/fail."""
    lines = [
        f"# RAG Evaluation Report — {report.run_name}",
        "",
        f"**Run ID:** `{report.run_id}`  ",
        f"**Timestamp:** {report.timestamp}  ",
        f"**Mode:** {report.mode}  ",
        f"**Target:** {report.target}  ",
        f"**Total Questions:** {report.total_questions}  ",
        "",
        "## Score Summary",
        "",
        "| Metric | Score | Threshold | Status |",
        "|--------|-------|-----------|--------|",
    ]

    metrics = {
        "Faithfulness": ("faithfulness", report.faithfulness),
        "Answer Relevancy": ("answer_relevancy", report.answer_relevancy),
        "Context Recall": ("context_recall", report.context_recall),
        "Context Precision": ("context_precision", report.context_precision),
        "Hallucination Rate": ("hallucination_rate", report.hallucination_rate),
    }

    for label, (key, score) in metrics.items():
        if thresholds and key != "hallucination_rate":
            threshold_key = f"{key}_min"
            threshold_val = thresholds.get(threshold_key, "—")
            if isinstance(threshold_val, (int, float)):
                status = "PASS" if score >= threshold_val else "FAIL"
            else:
                status = "—"
            lines.append(f"| {label} | {score:.4f} | {threshold_val} | {status} |")
        else:
            lines.append(f"| {label} | {score:.4f} | — | — |")

    lines.extend([
        "",
        "## Per-Question Breakdown",
        "",
    ])

    for i, detail in enumerate(report.details, 1):
        lines.extend([
            f"### Q{i}: {detail.question}",
            f"- **Ground Truth:** {detail.ground_truth}",
            f"- **Answer:** {detail.answer}",
            f"- **Faithfulness:** {detail.faithfulness:.4f}",
            f"- **Answer Relevancy:** {detail.answer_relevancy:.4f}",
            f"- **Context Recall:** {detail.context_recall:.4f}",
            f"- **Context Precision:** {detail.context_precision:.4f}",
            "",
        ])

    content = "\n".join(lines)
    with open(path, "w") as f:
        f.write(content)
    logger.info(f"Markdown report written to {path}")
    return path


def push_to_langsmith(report, project_name: str = "rag-eval"):
    """Push eval run to LangSmith as a named experiment."""
    api_key = os.environ.get("LANGSMITH_API_KEY")
    if not api_key:
        logger.warning("LANGSMITH_API_KEY not set — skipping LangSmith push")
        return None

    try:
        from langsmith import Client

        ls_client = Client(api_key=api_key)

        # Create or get project
        try:
            ls_client.create_project(project_name)
        except Exception:
            pass  # Project may already exist

        # Log the evaluation run
        run = ls_client.create_run(
            name=report.run_name,
            run_type="chain",
            project_name=project_name,
            inputs={"total_questions": report.total_questions, "mode": report.mode},
            outputs={
                "faithfulness": report.faithfulness,
                "answer_relevancy": report.answer_relevancy,
                "context_recall": report.context_recall,
                "context_precision": report.context_precision,
                "hallucination_rate": report.hallucination_rate,
            },
        )
        logger.info(f"Pushed eval run to LangSmith project '{project_name}'")
        return run

    except Exception as e:
        logger.warning(f"Failed to push to LangSmith: {e}")
        return None

"""
evaluator.py — Run evaluations and compute RAGAS metrics.
"""

import os
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class QuestionResult:
    question: str
    ground_truth: str
    answer: str
    contexts: list[str]
    faithfulness: float = 0.0
    answer_relevancy: float = 0.0
    context_recall: float = 0.0
    context_precision: float = 0.0


@dataclass
class EvalReport:
    run_id: str = ""
    run_name: str = ""
    mode: str = ""
    target: str = ""
    timestamp: str = ""
    total_questions: int = 0
    faithfulness: float = 0.0
    answer_relevancy: float = 0.0
    context_recall: float = 0.0
    context_precision: float = 0.0
    hallucination_rate: float = 0.0
    details: list[QuestionResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _try_ragas_evaluate(questions, answers, contexts_list, ground_truths):
    """Attempt evaluation with RAGAS library."""
    try:
        from datasets import Dataset
        from ragas import evaluate as ragas_evaluate
        from ragas.metrics import (
            faithfulness,
            answer_relevancy,
            context_recall,
            context_precision,
        )

        eval_data = {
            "question": questions,
            "answer": answers,
            "contexts": contexts_list,
            "ground_truth": ground_truths,
        }

        dataset = Dataset.from_dict(eval_data)
        result = ragas_evaluate(
            dataset,
            metrics=[faithfulness, answer_relevancy, context_recall, context_precision],
        )

        df = result.to_pandas()
        per_question = []
        for _, row in df.iterrows():
            per_question.append({
                "faithfulness": float(row.get("faithfulness", 0)),
                "answer_relevancy": float(row.get("answer_relevancy", 0)),
                "context_recall": float(row.get("context_recall", 0)),
                "context_precision": float(row.get("context_precision", 0)),
            })

        avg_scores = {
            "faithfulness": float(df["faithfulness"].mean()) if "faithfulness" in df else 0,
            "answer_relevancy": float(df["answer_relevancy"].mean()) if "answer_relevancy" in df else 0,
            "context_recall": float(df["context_recall"].mean()) if "context_recall" in df else 0,
            "context_precision": float(df["context_precision"].mean()) if "context_precision" in df else 0,
        }
        return avg_scores, per_question

    except Exception as e:
        logger.warning(f"RAGAS evaluation failed, falling back to LLM-as-judge: {e}")
        return None, None


def _llm_judge_evaluate(questions, answers, contexts_list, ground_truths):
    """Fallback: use OpenAI as LLM-as-judge to score metrics."""
    from openai import OpenAI
    import json

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        # Return zero scores if no key
        n = len(questions)
        return {
            "faithfulness": 0, "answer_relevancy": 0,
            "context_recall": 0, "context_precision": 0,
        }, [{"faithfulness": 0, "answer_relevancy": 0, "context_recall": 0, "context_precision": 0}] * n

    client = OpenAI(api_key=api_key)
    per_question = []

    for q, a, ctx, gt in zip(questions, answers, contexts_list, ground_truths):
        ctx_text = "\n".join(ctx) if ctx else "(no context)"
        prompt = f"""You are an expert evaluator for RAG systems. Score the following on a scale of 0.0 to 1.0:

Question: {q}
Ground Truth: {gt}
Generated Answer: {a}
Retrieved Contexts: {ctx_text}

Score these metrics:
1. faithfulness: How factually consistent is the answer with the contexts? (1.0 = fully faithful)
2. answer_relevancy: How relevant is the answer to the question? (1.0 = perfectly relevant)
3. context_recall: How much of the ground truth is covered by the contexts? (1.0 = full recall)
4. context_precision: How much of the retrieved context is relevant? (1.0 = all relevant)

Return ONLY a JSON object: {{"faithfulness": X, "answer_relevancy": X, "context_recall": X, "context_precision": X}}"""

        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                response_format={"type": "json_object"},
            )
            scores = json.loads(response.choices[0].message.content)
            per_question.append({
                "faithfulness": float(scores.get("faithfulness", 0)),
                "answer_relevancy": float(scores.get("answer_relevancy", 0)),
                "context_recall": float(scores.get("context_recall", 0)),
                "context_precision": float(scores.get("context_precision", 0)),
            })
        except Exception as e:
            logger.error(f"LLM judge failed for question: {e}")
            per_question.append({
                "faithfulness": 0, "answer_relevancy": 0,
                "context_recall": 0, "context_precision": 0,
            })

    n = len(per_question)
    avg_scores = {
        "faithfulness": sum(s["faithfulness"] for s in per_question) / max(n, 1),
        "answer_relevancy": sum(s["answer_relevancy"] for s in per_question) / max(n, 1),
        "context_recall": sum(s["context_recall"] for s in per_question) / max(n, 1),
        "context_precision": sum(s["context_precision"] for s in per_question) / max(n, 1),
    }
    return avg_scores, per_question


def evaluate(adapter, dataset: list[dict], run_name: str = "", run_id: str = "") -> EvalReport:
    """
    Run all questions through the adapter, score with RAGAS metrics.
    Falls back to LLM-as-judge if RAGAS fails.
    """
    import uuid

    if not run_id:
        run_id = str(uuid.uuid4())
    if not run_name:
        run_name = f"eval-{run_id[:8]}"

    questions = []
    ground_truths = []
    answers = []
    contexts_list = []
    details = []

    for item in dataset:
        q = item["question"]
        gt = item["ground_truth"]
        relevant_ctx = item.get("relevant_contexts", [])

        try:
            result = adapter.query(q)
            answer = result.get("answer", "")
            contexts = result.get("contexts", [])
        except Exception as e:
            logger.error(f"Adapter query failed for '{q}': {e}")
            answer = f"ERROR: {e}"
            contexts = []

        questions.append(q)
        ground_truths.append(gt)
        answers.append(answer)
        contexts_list.append(contexts if contexts else relevant_ctx)

    # Try RAGAS first, fall back to LLM-as-judge
    avg_scores, per_q_scores = _try_ragas_evaluate(
        questions, answers, contexts_list, ground_truths
    )
    if avg_scores is None:
        avg_scores, per_q_scores = _llm_judge_evaluate(
            questions, answers, contexts_list, ground_truths
        )

    # Build detail results
    for i, item in enumerate(dataset):
        scores = per_q_scores[i] if i < len(per_q_scores) else {}
        details.append(QuestionResult(
            question=questions[i],
            ground_truth=ground_truths[i],
            answer=answers[i],
            contexts=contexts_list[i],
            faithfulness=scores.get("faithfulness", 0),
            answer_relevancy=scores.get("answer_relevancy", 0),
            context_recall=scores.get("context_recall", 0),
            context_precision=scores.get("context_precision", 0),
        ))

    report = EvalReport(
        run_id=run_id,
        run_name=run_name,
        mode=getattr(adapter, '_mode', 'unknown'),
        target=getattr(adapter, '_target', 'unknown'),
        timestamp=datetime.now(timezone.utc).isoformat(),
        total_questions=len(dataset),
        faithfulness=avg_scores["faithfulness"],
        answer_relevancy=avg_scores["answer_relevancy"],
        context_recall=avg_scores["context_recall"],
        context_precision=avg_scores["context_precision"],
        hallucination_rate=round(1 - avg_scores["faithfulness"], 4),
        details=details,
    )
    return report

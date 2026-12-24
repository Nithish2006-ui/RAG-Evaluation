"""
thresholds.py — Load eval_config.yaml and check pass/fail.
"""

import yaml


def load_config(path: str) -> dict:
    """Load eval_config.yaml with per-metric minimums."""
    with open(path, "r") as f:
        config = yaml.safe_load(f)
    return config


def check(report, config: dict) -> tuple[bool, list[str]]:
    """
    Check report against thresholds.
    Returns (passed: bool, failures: list[str]).
    """
    failures = []

    metric_checks = [
        ("faithfulness", "faithfulness_min", report.faithfulness),
        ("answer_relevancy", "answer_relevancy_min", report.answer_relevancy),
        ("context_recall", "context_recall_min", report.context_recall),
        ("context_precision", "context_precision_min", report.context_precision),
    ]

    for metric_name, config_key, actual_value in metric_checks:
        threshold = config.get(config_key)
        if threshold is not None and actual_value < threshold:
            failures.append(
                f"{metric_name}: {actual_value:.4f} < {threshold} (minimum)"
            )

    # Check hallucination rate max
    hallucination_max = config.get("hallucination_rate_max")
    if hallucination_max is not None and report.hallucination_rate > hallucination_max:
        failures.append(
            f"hallucination_rate: {report.hallucination_rate:.4f} > {hallucination_max} (maximum)"
        )

    passed = len(failures) == 0
    return passed, failures

"""
test_thresholds.py — Unit tests for thresholds.py.
"""

import pytest
import tempfile
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rag_eval.thresholds import load_config, check
from rag_eval.evaluator import EvalReport


@pytest.fixture
def sample_config_file():
    content = """
faithfulness_min: 0.85
answer_relevancy_min: 0.80
context_recall_min: 0.75
context_precision_min: 0.75
hallucination_rate_max: 0.15
"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(content)
        f.flush()
        yield f.name
    os.unlink(f.name)


@pytest.fixture
def passing_report():
    return EvalReport(
        run_id="test-pass",
        faithfulness=0.90,
        answer_relevancy=0.85,
        context_recall=0.80,
        context_precision=0.80,
        hallucination_rate=0.10,
    )


@pytest.fixture
def failing_report():
    return EvalReport(
        run_id="test-fail",
        faithfulness=0.60,
        answer_relevancy=0.50,
        context_recall=0.40,
        context_precision=0.30,
        hallucination_rate=0.40,
    )


class TestLoadConfig:
    def test_load_valid_config(self, sample_config_file):
        config = load_config(sample_config_file)
        assert config["faithfulness_min"] == 0.85
        assert config["answer_relevancy_min"] == 0.80
        assert config["context_recall_min"] == 0.75
        assert config["context_precision_min"] == 0.75
        assert config["hallucination_rate_max"] == 0.15

    def test_load_nonexistent_file(self):
        with pytest.raises(FileNotFoundError):
            load_config("/nonexistent/path.yaml")


class TestCheck:
    def test_passing_report(self, passing_report, sample_config_file):
        config = load_config(sample_config_file)
        passed, failures = check(passing_report, config)
        assert passed is True
        assert failures == []

    def test_failing_report(self, failing_report, sample_config_file):
        config = load_config(sample_config_file)
        passed, failures = check(failing_report, config)
        assert passed is False
        assert len(failures) > 0

    def test_specific_failures(self, sample_config_file):
        config = load_config(sample_config_file)
        report = EvalReport(
            run_id="test",
            faithfulness=0.70,  # Below 0.85
            answer_relevancy=0.90,  # Above 0.80
            context_recall=0.60,  # Below 0.75
            context_precision=0.80,  # Above 0.75
            hallucination_rate=0.30,  # Above 0.15
        )
        passed, failures = check(report, config)
        assert passed is False
        assert any("faithfulness" in f for f in failures)
        assert any("context_recall" in f for f in failures)
        assert any("hallucination_rate" in f for f in failures)
        assert not any("answer_relevancy" in f for f in failures)

    def test_edge_case_exact_threshold(self, sample_config_file):
        config = load_config(sample_config_file)
        report = EvalReport(
            run_id="edge",
            faithfulness=0.85,
            answer_relevancy=0.80,
            context_recall=0.75,
            context_precision=0.75,
            hallucination_rate=0.15,
        )
        passed, failures = check(report, config)
        assert passed is True

    def test_empty_config(self):
        report = EvalReport(run_id="test", faithfulness=0.5)
        passed, failures = check(report, {})
        assert passed is True
        assert failures == []

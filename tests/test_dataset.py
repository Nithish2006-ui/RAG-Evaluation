"""
test_dataset.py — Unit tests for dataset.py (mock OpenAI).
"""

import pytest
import json
import tempfile
import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rag_eval.dataset import load_dataset, generate_dataset


@pytest.fixture
def sample_dataset_file():
    data = [
        {
            "question": "What is RAG?",
            "ground_truth": "RAG combines retrieval with generation.",
            "relevant_contexts": ["RAG is a technique..."],
        },
        {
            "question": "What is chunking?",
            "ground_truth": "Chunking splits documents into pieces.",
            "relevant_contexts": ["Chunking is a process..."],
        },
    ]
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(data, f)
        f.flush()
        yield f.name
    os.unlink(f.name)


class TestLoadDataset:
    def test_load_valid_dataset(self, sample_dataset_file):
        data = load_dataset(sample_dataset_file)
        assert len(data) == 2
        assert data[0]["question"] == "What is RAG?"
        assert "ground_truth" in data[0]
        assert "relevant_contexts" in data[0]

    def test_load_adds_missing_contexts(self):
        data = [{"question": "Q?", "ground_truth": "A."}]
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            f.flush()
            result = load_dataset(f.name)
        os.unlink(f.name)
        assert result[0]["relevant_contexts"] == []

    def test_load_missing_question_fails(self):
        data = [{"ground_truth": "A."}]
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            f.flush()
            with pytest.raises(AssertionError):
                load_dataset(f.name)
        os.unlink(f.name)

    def test_load_nonexistent_file(self):
        with pytest.raises(FileNotFoundError):
            load_dataset("/nonexistent/dataset.json")


class TestGenerateDataset:
    @patch("rag_eval.dataset.OpenAI")
    def test_generate_with_mock_openai(self, MockOpenAI):
        mock_client = MagicMock()
        MockOpenAI.return_value = mock_client

        generated_data = [
            {
                "question": f"Q{i}?",
                "ground_truth": f"Answer {i}",
                "relevant_contexts": [f"Context {i}"],
            }
            for i in range(5)
        ]
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content=json.dumps({"items": generated_data})))
        ]
        mock_client.chat.completions.create.return_value = mock_response

        docs = ["Document chunk 1", "Document chunk 2"]
        result = generate_dataset(docs, n=5, api_key="fake-key")

        assert len(result) == 5
        assert result[0]["question"] == "Q0?"
        assert "ground_truth" in result[0]
        assert "relevant_contexts" in result[0]

    @patch("rag_eval.dataset.OpenAI")
    def test_generate_normalizes_fields(self, MockOpenAI):
        mock_client = MagicMock()
        MockOpenAI.return_value = mock_client

        # Response uses "answer" instead of "ground_truth"
        generated_data = [
            {"question": "Q?", "answer": "A", "contexts": ["C1"]},
        ]
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content=json.dumps({"items": generated_data})))
        ]
        mock_client.chat.completions.create.return_value = mock_response

        result = generate_dataset(["doc"], n=1, api_key="fake-key")
        assert result[0]["ground_truth"] == "A"
        assert result[0]["relevant_contexts"] == ["C1"]

    def test_generate_no_api_key_fails(self):
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="OPENAI_API_KEY"):
                generate_dataset(["doc"], n=1)

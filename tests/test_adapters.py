"""
test_adapters.py — Unit tests for HTTPAdapter (mock httpx).
"""

import pytest
from unittest.mock import patch, MagicMock
import httpx
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rag_eval.adapters import HTTPAdapter, FunctionAdapter


class TestHTTPAdapter:
    """Tests for HTTPAdapter with mocked httpx."""

    def test_successful_query(self):
        adapter = HTTPAdapter(base_url="https://test-rag.com", api_key="test-key")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "answer": "Test answer",
            "contexts": ["Context 1", "Context 2"],
        }
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.Client") as MockClient:
            mock_client = MagicMock()
            mock_client.post.return_value = mock_response
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_client

            result = adapter.query("What is RAG?")

        assert result["answer"] == "Test answer"
        assert result["contexts"] == ["Context 1", "Context 2"]

    def test_bearer_auth_header(self):
        adapter = HTTPAdapter(base_url="https://test-rag.com", api_key="my-secret")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"answer": "ok", "contexts": []}
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.Client") as MockClient:
            mock_client = MagicMock()
            mock_client.post.return_value = mock_response
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_client

            adapter.query("test")

            call_kwargs = mock_client.post.call_args
            assert "Bearer my-secret" in str(call_kwargs)

    def test_retry_on_5xx(self):
        adapter = HTTPAdapter(base_url="https://test-rag.com", api_key="key")

        error_response = MagicMock()
        error_response.status_code = 503
        error_response.request = MagicMock()

        success_response = MagicMock()
        success_response.status_code = 200
        success_response.json.return_value = {"answer": "ok", "contexts": []}
        success_response.raise_for_status = MagicMock()

        with patch("httpx.Client") as MockClient:
            mock_client = MagicMock()
            mock_client.post.side_effect = [error_response, success_response]
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_client

            with patch("time.sleep"):
                result = adapter.query("test")

        assert result["answer"] == "ok"

    def test_response_normalization_with_result_field(self):
        adapter = HTTPAdapter(base_url="https://test-rag.com", api_key="key")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "result": "Normalized answer",
            "source_documents": [{"page_content": "Doc 1"}],
        }
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.Client") as MockClient:
            mock_client = MagicMock()
            mock_client.post.return_value = mock_response
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_client

            result = adapter.query("test")

        assert result["answer"] == "Normalized answer"
        assert result["contexts"] == ["Doc 1"]

    def test_url_construction(self):
        adapter = HTTPAdapter(base_url="https://test-rag.com/", api_key="key")
        assert adapter.base_url == "https://test-rag.com"


class TestFunctionAdapter:
    """Tests for FunctionAdapter with mock chain."""

    def test_successful_query(self):
        mock_chain = MagicMock()
        mock_doc = MagicMock()
        mock_doc.page_content = "Source doc content"
        mock_chain.invoke.return_value = {
            "result": "Chain answer",
            "source_documents": [mock_doc],
        }

        adapter = FunctionAdapter(mock_chain)
        result = adapter.query("What is AI?")

        assert result["answer"] == "Chain answer"
        assert result["contexts"] == ["Source doc content"]
        mock_chain.invoke.assert_called_once_with({"query": "What is AI?"})

    def test_empty_source_documents(self):
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = {"result": "Answer", "source_documents": []}
        adapter = FunctionAdapter(mock_chain)
        result = adapter.query("test")
        assert result["contexts"] == []

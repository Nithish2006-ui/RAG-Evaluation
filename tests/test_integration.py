"""
test_integration.py — Integration test with FunctionAdapter + in-memory ChromaDB.
"""

import pytest
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

OPENAI_KEY = os.environ.get("OPENAI_API_KEY", "")
skip_no_key = pytest.mark.skipif(not OPENAI_KEY, reason="OPENAI_API_KEY not set")


@skip_no_key
class TestFunctionAdapterIntegration:
    """Integration test: FunctionAdapter against a tiny in-memory Chroma store."""

    @pytest.fixture(autouse=True)
    def setup_chain(self):
        """Set up a small ChromaDB vector store with 3 documents and a RetrievalQA chain."""
        from langchain_openai import OpenAIEmbeddings, ChatOpenAI
        from langchain_community.vectorstores import Chroma
        from langchain_classic.chains import RetrievalQA
        from langchain_core.documents import Document

        docs = [
            Document(
                page_content="Python is a high-level programming language known for its readability and versatility. It was created by Guido van Rossum and first released in 1991.",
                metadata={"source": "doc1"},
            ),
            Document(
                page_content="Machine learning is a subset of artificial intelligence that enables systems to learn from data and improve from experience without being explicitly programmed.",
                metadata={"source": "doc2"},
            ),
            Document(
                page_content="FastAPI is a modern, fast web framework for building APIs with Python. It is based on standard Python type hints and supports automatic API documentation.",
                metadata={"source": "doc3"},
            ),
        ]

        embeddings = OpenAIEmbeddings(api_key=OPENAI_KEY)
        vectorstore = Chroma.from_documents(docs, embeddings)
        retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

        llm = ChatOpenAI(model="gpt-4o", api_key=OPENAI_KEY, temperature=0)
        self.chain = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=retriever,
            return_source_documents=True,
        )

    def test_function_adapter_query(self):
        from rag_eval.adapters import FunctionAdapter

        adapter = FunctionAdapter(self.chain)
        result = adapter.query("What is Python?")

        assert "answer" in result
        assert "contexts" in result
        assert isinstance(result["answer"], str)
        assert len(result["answer"]) > 0
        assert isinstance(result["contexts"], list)
        assert len(result["contexts"]) > 0

    def test_function_adapter_returns_relevant_context(self):
        from rag_eval.adapters import FunctionAdapter

        adapter = FunctionAdapter(self.chain)
        result = adapter.query("What is FastAPI?")

        assert any("FastAPI" in ctx for ctx in result["contexts"])

    def test_function_adapter_with_evaluator(self):
        from rag_eval.adapters import FunctionAdapter
        from rag_eval.evaluator import evaluate

        adapter = FunctionAdapter(self.chain)
        adapter._mode = "function"
        adapter._target = "test_chain"

        dataset = [
            {
                "question": "Who created Python?",
                "ground_truth": "Guido van Rossum created Python.",
                "relevant_contexts": [
                    "Python was created by Guido van Rossum and first released in 1991."
                ],
            },
        ]

        report = evaluate(adapter, dataset, run_name="integration-test")

        assert report.total_questions == 1
        assert report.run_name == "integration-test"
        assert 0 <= report.faithfulness <= 1
        assert 0 <= report.hallucination_rate <= 1

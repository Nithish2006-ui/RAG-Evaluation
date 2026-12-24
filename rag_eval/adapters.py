"""
adapters.py — Abstract + concrete adapters for querying RAG systems.
"""

from abc import ABC, abstractmethod
import importlib
import time
import httpx


class RAGAdapter(ABC):
    """Abstract base class for RAG system adapters."""

    @abstractmethod
    def query(self, question: str) -> dict:
        """
        Query the RAG system.
        Returns {"answer": str, "contexts": list[str]}
        """
        ...


class FunctionAdapter(RAGAdapter):
    """Wraps a LangChain RetrievalQA chain; calls it directly."""

    def __init__(self, chain):
        self.chain = chain

    def query(self, question: str) -> dict:
        result = self.chain.invoke({"query": question})
        answer = result.get("result", "")
        source_docs = result.get("source_documents", [])
        contexts = [doc.page_content for doc in source_docs]
        return {"answer": answer, "contexts": contexts}


class HTTPAdapter(RAGAdapter):
    """
    POSTs {"question": ...} to {base_url}/query with Bearer auth.
    Implements exponential-backoff retry (3 attempts) on 5xx errors.
    """

    def __init__(self, base_url: str, api_key: str, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def query(self, question: str) -> dict:
        url = f"{self.base_url}/query"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {"question": question}

        last_exc = None
        for attempt in range(3):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(url, json=payload, headers=headers)

                if resp.status_code >= 500:
                    last_exc = httpx.HTTPStatusError(
                        f"Server error {resp.status_code}",
                        request=resp.request,
                        response=resp,
                    )
                    wait = 2 ** attempt
                    time.sleep(wait)
                    continue

                resp.raise_for_status()
                data = resp.json()

                # Normalize response to standard schema
                answer = data.get("answer", data.get("result", ""))
                contexts = data.get("contexts", data.get("source_documents", []))
                if contexts and isinstance(contexts[0], dict):
                    contexts = [c.get("page_content", str(c)) for c in contexts]

                return {"answer": answer, "contexts": contexts}

            except httpx.HTTPStatusError:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise
            except httpx.RequestError as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise

        if last_exc:
            raise last_exc
        raise RuntimeError("All retry attempts exhausted")


def load_adapter_from_module(module_path: str, attr: str) -> FunctionAdapter:
    """Import a chain by dotted path and wrap it in FunctionAdapter."""
    mod = importlib.import_module(module_path)
    chain = getattr(mod, attr)
    return FunctionAdapter(chain)

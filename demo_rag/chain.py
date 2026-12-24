"""
chain.py — Build and expose a LangChain RetrievalQA chain backed by ChromaDB.

Usage (function mode):
    python -m rag_eval --mode function --module demo_rag.chain --attr rag_chain ...

Falls back to a simple keyword-matching pipeline if OpenAI key is unavailable.
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load env from backend/.env so OPENAI_API_KEY is available
_backend_env = Path(__file__).parent.parent / "backend" / ".env"
if _backend_env.exists():
    load_dotenv(_backend_env)

logger = logging.getLogger(__name__)

_chain_instance = None
_use_fallback = False


def _build_chain():
    """Build the RetrievalQA chain with ChromaDB vector store."""
    global _use_fallback

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        logger.warning("No OPENAI_API_KEY — using keyword-search fallback")
        _use_fallback = True
        return None

    try:
        from langchain_openai import OpenAIEmbeddings, ChatOpenAI
        from langchain_community.vectorstores import Chroma
        from langchain_classic.chains import RetrievalQA
        from langchain_core.documents import Document
        from demo_rag.documents import DOCUMENTS

        logger.info("Building demo RAG chain with %d documents...", len(DOCUMENTS))

        docs = [
            Document(page_content=d["content"], metadata=d["metadata"])
            for d in DOCUMENTS
        ]

        embeddings = OpenAIEmbeddings(api_key=api_key, model="text-embedding-3-small")
        vectorstore = Chroma.from_documents(
            docs, embeddings,
            collection_name="demo_rag_collection",
        )
        retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

        llm = ChatOpenAI(model="gpt-4o", api_key=api_key, temperature=0)
        chain = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=retriever,
            return_source_documents=True,
        )

        logger.info("Demo RAG chain ready (LangChain + ChromaDB + GPT-4o).")
        return chain

    except Exception as e:
        logger.warning("Failed to build LLM chain: %s — using keyword fallback", e)
        _use_fallback = True
        return None


def _keyword_search(question: str) -> dict:
    """Simple keyword-matching fallback when OpenAI is unavailable."""
    from demo_rag.documents import DOCUMENTS

    question_lower = question.lower()
    scored = []
    for doc in DOCUMENTS:
        content = doc["content"]
        words = question_lower.split()
        score = sum(1 for w in words if w in content.lower())
        scored.append((score, content))

    scored.sort(key=lambda x: -x[0])
    top_contexts = [c for _, c in scored[:3]]

    # Build a simple extractive answer from the top context
    best = top_contexts[0] if top_contexts else "No relevant information found."
    sentences = best.split(". ")
    relevant = [s for s in sentences if any(w in s.lower() for w in question_lower.split())]
    answer = ". ".join(relevant[:3]) + "." if relevant else sentences[0] + "."

    return {"answer": answer, "contexts": top_contexts}


def get_chain():
    """Get or build the singleton chain instance."""
    global _chain_instance
    if _chain_instance is None and not _use_fallback:
        _chain_instance = _build_chain()
    return _chain_instance


def query(question: str) -> dict:
    """Query the demo chain. Returns {"answer": str, "contexts": list[str]}."""
    chain = get_chain()

    if chain is None or _use_fallback:
        return _keyword_search(question)

    result = chain.invoke({"query": question})
    answer = result.get("result", "")
    source_docs = result.get("source_documents", [])
    contexts = [doc.page_content for doc in source_docs]
    return {"answer": answer, "contexts": contexts}


# Lazy proxy so `--attr rag_chain` works with the CLI
class _LazyChain:
    """Proxy that builds the real chain on first .invoke() call."""
    def invoke(self, *args, **kwargs):
        chain = get_chain()
        if chain is None:
            # Fallback for function mode
            q = args[0].get("query", "") if args else ""
            result = _keyword_search(q)
            return {"result": result["answer"], "source_documents": []}
        return chain.invoke(*args, **kwargs)

    def __call__(self, *args, **kwargs):
        return self.invoke(*args, **kwargs)


rag_chain = _LazyChain()

"""
documents.py — Sample knowledge base for the demo RAG pipeline.
Covers Python, FastAPI, machine learning, and RAG concepts.
"""

DOCUMENTS = [
    {
        "content": "Python is a high-level, interpreted programming language created by Guido van Rossum and first released in 1991. It emphasizes code readability with significant use of indentation. Python supports multiple programming paradigms including procedural, object-oriented, and functional programming. It has a comprehensive standard library and a large ecosystem of third-party packages available through PyPI.",
        "metadata": {"source": "python-basics", "topic": "programming"},
    },
    {
        "content": "FastAPI is a modern, high-performance web framework for building APIs with Python 3.7+ based on standard Python type hints. It was created by Sebastian Ramirez. FastAPI automatically generates OpenAPI documentation, supports async/await natively, and uses Pydantic for data validation. It is one of the fastest Python web frameworks, comparable to Node.js and Go in performance benchmarks.",
        "metadata": {"source": "fastapi-docs", "topic": "web-frameworks"},
    },
    {
        "content": "Machine learning is a subset of artificial intelligence that enables computers to learn patterns from data without being explicitly programmed. The three main types are supervised learning (training with labeled data), unsupervised learning (finding patterns in unlabeled data), and reinforcement learning (learning through trial and reward). Popular ML frameworks include scikit-learn, TensorFlow, and PyTorch.",
        "metadata": {"source": "ml-fundamentals", "topic": "machine-learning"},
    },
    {
        "content": "Retrieval-Augmented Generation (RAG) is a technique that enhances large language models by first retrieving relevant documents from an external knowledge base, then using those documents as context when generating a response. This approach reduces hallucination, keeps answers grounded in factual sources, and allows the model's knowledge to be updated without retraining. Key components include a document store, an embedding model, a retriever, and a generator.",
        "metadata": {"source": "rag-overview", "topic": "rag"},
    },
    {
        "content": "Vector databases store data as high-dimensional vectors (embeddings) and support fast similarity search. Popular vector databases include Chroma, Pinecone, Weaviate, Milvus, and FAISS. They use algorithms like HNSW (Hierarchical Navigable Small World) and IVF (Inverted File Index) for approximate nearest-neighbor search. In RAG systems, vector databases serve as the retrieval layer, storing document embeddings and returning the most semantically similar chunks for a given query.",
        "metadata": {"source": "vector-db-guide", "topic": "databases"},
    },
    {
        "content": "LangChain is an open-source framework for building applications powered by language models. It provides abstractions for chains (sequences of LLM calls), agents (LLMs that decide which tools to use), memory (conversation history), and retrieval (RAG pipelines). LangChain supports multiple LLM providers including OpenAI, Anthropic, and Google, and integrates with vector stores like Chroma and Pinecone for document retrieval.",
        "metadata": {"source": "langchain-docs", "topic": "frameworks"},
    },
    {
        "content": "RAGAS (Retrieval Augmented Generation Assessment) is an evaluation framework for RAG pipelines. It provides metrics such as faithfulness (factual consistency of the answer with the context), answer relevancy (relevance of the answer to the question), context recall (how much ground truth is covered by retrieved contexts), and context precision (what fraction of retrieved contexts is relevant). These metrics use an LLM as a judge to evaluate quality.",
        "metadata": {"source": "ragas-docs", "topic": "evaluation"},
    },
    {
        "content": "Prompt engineering is the practice of designing and refining input prompts to get optimal outputs from language models. Key techniques include few-shot prompting (providing examples), chain-of-thought prompting (asking the model to reason step by step), system prompts (setting context and behavior), and retrieval-augmented prompting (injecting relevant context). Good prompts are specific, provide context, and include format instructions for the desired output.",
        "metadata": {"source": "prompt-engineering", "topic": "llm-techniques"},
    },
]

DATASET = [
    {
        "question": "Who created Python and when was it released?",
        "ground_truth": "Python was created by Guido van Rossum and first released in 1991.",
        "relevant_contexts": [DOCUMENTS[0]["content"]],
    },
    {
        "question": "What is FastAPI and who created it?",
        "ground_truth": "FastAPI is a modern, high-performance web framework for building APIs with Python, created by Sebastian Ramirez. It supports async/await and auto-generates OpenAPI documentation.",
        "relevant_contexts": [DOCUMENTS[1]["content"]],
    },
    {
        "question": "What are the three main types of machine learning?",
        "ground_truth": "The three main types are supervised learning (training with labeled data), unsupervised learning (finding patterns in unlabeled data), and reinforcement learning (learning through trial and reward).",
        "relevant_contexts": [DOCUMENTS[2]["content"]],
    },
    {
        "question": "What is RAG and what are its key components?",
        "ground_truth": "RAG (Retrieval-Augmented Generation) enhances LLMs by retrieving relevant documents from a knowledge base before generating responses. Key components include a document store, embedding model, retriever, and generator.",
        "relevant_contexts": [DOCUMENTS[3]["content"]],
    },
    {
        "question": "What algorithms do vector databases use for similarity search?",
        "ground_truth": "Vector databases use algorithms like HNSW (Hierarchical Navigable Small World) and IVF (Inverted File Index) for approximate nearest-neighbor search.",
        "relevant_contexts": [DOCUMENTS[4]["content"]],
    },
    {
        "question": "What abstractions does LangChain provide?",
        "ground_truth": "LangChain provides abstractions for chains (sequences of LLM calls), agents (LLMs that decide which tools to use), memory (conversation history), and retrieval (RAG pipelines).",
        "relevant_contexts": [DOCUMENTS[5]["content"]],
    },
    {
        "question": "What metrics does RAGAS provide for RAG evaluation?",
        "ground_truth": "RAGAS provides faithfulness (factual consistency), answer relevancy (relevance to question), context recall (ground truth coverage), and context precision (relevant context fraction).",
        "relevant_contexts": [DOCUMENTS[6]["content"]],
    },
    {
        "question": "What is chain-of-thought prompting?",
        "ground_truth": "Chain-of-thought prompting is a technique that asks the model to reason step by step, improving the quality of outputs for complex reasoning tasks.",
        "relevant_contexts": [DOCUMENTS[7]["content"]],
    },
]

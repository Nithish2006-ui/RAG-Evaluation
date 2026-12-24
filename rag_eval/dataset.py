"""
dataset.py — Load and generate evaluation datasets.
"""

import json
import os
from openai import OpenAI


def load_dataset(path: str) -> list[dict]:
    """Load a JSON dataset of [{question, ground_truth, relevant_contexts}]."""
    with open(path, "r") as f:
        data = json.load(f)
    for item in data:
        assert "question" in item, "Each item must have a 'question' field"
        assert "ground_truth" in item, "Each item must have a 'ground_truth' field"
        if "relevant_contexts" not in item:
            item["relevant_contexts"] = []
    return data


def generate_dataset(docs: list[str], n: int = 20, api_key: str | None = None) -> list[dict]:
    """
    Use OpenAI GPT-4o to auto-generate QA pairs from provided text chunks.
    Returns list of {question, ground_truth, relevant_contexts}.
    """
    key = api_key or os.environ.get("OPENAI_API_KEY")
    if not key:
        raise ValueError("OPENAI_API_KEY required for dataset generation")

    client = OpenAI(api_key=key)

    combined = "\n\n---\n\n".join(docs)
    prompt = f"""You are an expert at creating evaluation datasets for RAG systems.

Given the following text chunks, generate exactly {n} question-answer pairs.
Each pair should:
1. Have a clear, specific question that can be answered from the provided text
2. Have a concise, accurate ground_truth answer
3. Include the relevant_contexts (the text chunks used to answer)

Text chunks:
{combined}

Return a JSON array with objects having these fields:
- "question": the question string
- "ground_truth": the correct answer string
- "relevant_contexts": array of relevant text snippets from the chunks

Return ONLY the JSON array, no other text."""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    parsed = json.loads(content)

    # Handle both {"items": [...]} and [...] formats
    if isinstance(parsed, dict):
        items = parsed.get("items", parsed.get("questions", parsed.get("dataset", [])))
        if not items:
            items = list(parsed.values())[0] if parsed else []
    else:
        items = parsed

    # Validate and normalize
    result = []
    for item in items[:n]:
        result.append({
            "question": item.get("question", ""),
            "ground_truth": item.get("ground_truth", item.get("answer", "")),
            "relevant_contexts": item.get("relevant_contexts", item.get("contexts", [])),
        })

    return result

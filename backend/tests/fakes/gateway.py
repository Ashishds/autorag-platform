"""Deterministic stand-in for the OpenAI-compatible gateway and Cohere rerank.

Used by the integration tests and by the Docker Compose smoke test, so neither needs API keys,
network access or money. Depends only on FastAPI: Compose mounts this file on its own.
"""

from __future__ import annotations

import hashlib
import json
import math
import re

from fastapi import FastAPI

DIM = 768
# Lands an otherwise perfect run between the improve and deploy thresholds, which is the band
# where the optimization loop keeps proposing variants.
JUDGE_SCORE = 0.6
STOPWORDS = set("a an and are did do for in is it of on or the to was were what who which".split())

app = FastAPI()


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS]


def embed(text: str) -> list[float]:
    """Hashed bag of words: texts sharing words are close, and results never change."""
    vec = [0.0] * DIM
    for word in words(text):
        vec[int(hashlib.sha256(word.encode()).hexdigest(), 16) % DIM] += 1.0
    norm = math.sqrt(sum(x * x for x in vec))
    return [x / norm for x in vec] if norm else [1.0] + [0.0] * (DIM - 1)


def overlap(question: str, text: str) -> float:
    asked = set(words(question))
    return len(asked & set(words(text))) / max(len(asked), 1)


def reply(prompt: str) -> str:
    if "--- START OCR ---" in prompt:
        return (
            "--- START OCR ---\npixel\n--- END OCR ---\n"
            "--- START CAPTION ---\nA screenshot image of a single pixel\n--- END CAPTION ---"
        )
    if prompt.startswith("Rate "):
        return json.dumps({"score": JUDGE_SCORE, "reasoning": "fixed test score"})
    if "generate ONE factual question" in prompt:
        chunk = prompt.split("Chunk:\n", 1)[1].split("\n\nRespond as JSON", 1)[0]
        topic = " ".join(chunk.split()[:8]).replace('"', "")
        return json.dumps({"question": f"What about {topic}?", "expected_answer": chunk[:200]})
    if "Question: " in prompt and "Context:\n" in prompt:
        context, question = prompt.split("Context:\n", 1)[1].rsplit("\n\nQuestion: ", 1)
        best = max(context.split("\n"), key=lambda line: overlap(question, line))
        if overlap(question, best) < 0.5:
            return "I don't know."
        return re.sub(r"^\[\d+\]\s*", "", best) + " [1]"
    return "ok"


def prompt_text(messages: list[dict]) -> str:
    content = messages[-1]["content"]
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text", "") for part in content)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/v1/chat/completions")
def chat(body: dict) -> dict:
    message = {"role": "assistant", "content": reply(prompt_text(body["messages"]))}
    return {
        "id": "fake",
        "object": "chat.completion",
        "created": 0,
        "model": body["model"],
        "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


@app.post("/v1/embeddings")
def embeddings(body: dict) -> dict:
    texts = [body["input"]] if isinstance(body["input"], str) else body["input"]
    return {
        "object": "list",
        "model": body["model"],
        "data": [
            {"object": "embedding", "index": i, "embedding": embed(t)} for i, t in enumerate(texts)
        ],
        "usage": {"prompt_tokens": 1, "total_tokens": 1},
    }


@app.post("/v2/rerank")
def rerank(body: dict) -> dict:
    scored = [
        {"index": i, "relevance_score": overlap(body["query"], doc)}
        for i, doc in enumerate(body["documents"])
    ]
    scored.sort(key=lambda r: r["relevance_score"], reverse=True)
    return {"id": "fake", "results": scored[: body.get("top_n") or len(scored)]}

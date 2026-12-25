"""Smoke test for a running stack: create a pipeline, upload a document, get an answer.

Run against the fake gateway (see docker-compose.smoke.yml):
    uv run --no-project scripts/smoke.py [http://localhost:8000]
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
API = f"{BASE}/api/v1"
DOCUMENT = b"The warranty on every Falcon drill lasts twenty four months.\n"
QUESTION = "What warranty does the Falcon drill have?"


def call(method: str, url: str, body: bytes | None = None, content_type: str = "application/json"):
    request = urllib.request.Request(
        url, data=body, method=method, headers={"Content-Type": content_type}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = json.load(response)
    if payload["status"] != "success":
        sys.exit(f"{method} {url} failed: {payload}")
    return payload["data"]


def wait_for(description: str, check, timeout: float = 90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(1)
    sys.exit(f"timed out waiting for {description}")


def healthy() -> bool:
    try:
        return urllib.request.urlopen(f"{BASE}/health", timeout=3).status == 200
    except (urllib.error.URLError, OSError):
        return False


def upload(pipeline_id: str) -> str:
    boundary = uuid.uuid4().hex
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="pipeline_id"\r\n\r\n'
        f"{pipeline_id}\r\n--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="warranty.txt"\r\n'
        "Content-Type: text/plain\r\n\r\n"
    ).encode() + DOCUMENT + f"\r\n--{boundary}--\r\n".encode()
    data = call("POST", f"{API}/ingest", body, f"multipart/form-data; boundary={boundary}")
    return data["document_id"]


wait_for("the API to be healthy", healthy)
pipeline = call(
    "POST",
    f"{API}/pipelines",
    json.dumps({"name": "Smoke", "chunking_strategy": "semantic", "config": {}}).encode(),
)
document_id = upload(pipeline["id"])


def ingested():
    job = call("GET", f"{API}/jobs/{document_id}")
    if job["status"] == "failed":
        sys.exit(f"ingestion failed: {job}")
    return job if job["status"] == "completed" else None


wait_for("the worker to ingest the document", ingested)
result = call(
    "POST", f"{API}/query", json.dumps({"pipeline_id": pipeline["id"], "q": QUESTION}).encode()
)
if "twenty four months" not in result["answer"] or not result["sources"]:
    sys.exit(f"unexpected answer: {result}")
print(f"smoke test passed: {result['answer']}")
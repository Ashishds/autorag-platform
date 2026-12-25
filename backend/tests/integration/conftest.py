"""Integration fixtures: a new Postgres database per session, a fake model gateway, temp storage."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

import asyncpg
import pytest
import uvicorn
from httpx import ASGITransport, AsyncClient

from tests.conftest import GATEWAY_PORT, LIVE, TEST_DATABASE, TEST_POSTGRES_URL
from tests.fakes.gateway import app as gateway_app

BACKEND = Path(__file__).resolve().parents[2]


async def _admin(sql: str) -> None:
    conn = await asyncpg.connect(TEST_POSTGRES_URL)
    try:
        await conn.execute(sql)
    finally:
        await conn.close()


@pytest.fixture(scope="session", autouse=True)
def services(tmp_path_factory):
    import asyncio

    if LIVE:
        pytest.skip("integration tests never run against live services")
    if not TEST_POSTGRES_URL:
        if os.environ.get("CI"):
            pytest.fail("TEST_POSTGRES_URL must be set in CI")
        pytest.skip("set TEST_POSTGRES_URL to a local Postgres with pgvector")
    if urlsplit(TEST_POSTGRES_URL).hostname not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail("TEST_POSTGRES_URL must be a local throwaway server")

    asyncio.run(_admin(f'CREATE DATABASE "{TEST_DATABASE}"'))
    server = uvicorn.Server(
        uvicorn.Config(gateway_app, host="127.0.0.1", port=GATEWAY_PORT, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    previous_dir = Path.cwd()
    try:
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, check=True
        )
        thread.start()
        deadline = time.monotonic() + 10
        while not server.started:
            assert time.monotonic() < deadline, "fake gateway did not start"
            time.sleep(0.05)
        # Local-disk storage writes to ./storage, so run from a temporary directory.
        os.chdir(tmp_path_factory.mktemp("storage"))
        yield
    finally:
        os.chdir(previous_dir)
        server.should_exit = True
        if thread.is_alive():
            thread.join(timeout=10)
        asyncio.run(_admin(f'DROP DATABASE IF EXISTS "{TEST_DATABASE}" WITH (FORCE)'))


@pytest.fixture
async def client():
    from app.main import app

    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            yield c


@pytest.fixture
def create_pipeline(client):
    async def _create(**overrides) -> str:
        body = {
            "name": "Integration",
            "chunking_strategy": "semantic",
            "retrieval_method": "hybrid",
            "llm_judge": "gpt-4o",
            "approval_mode": "human_in_loop",
            "config": {},
            **overrides,
        }
        return data_of(await client.post("/api/v1/pipelines", json=body))["id"]

    return _create


@pytest.fixture
def upload(client):
    async def _upload(pipeline_id: str, filename: str, content: bytes, mime: str) -> dict:
        doc = data_of(
            await client.post(
                "/api/v1/ingest",
                data={"pipeline_id": pipeline_id, "sensitive": "false"},
                files={"file": (filename, content, mime)},
            )
        )
        job = data_of(await client.get(f"/api/v1/jobs/{doc['document_id']}"))
        return {**job, "document_id": doc["document_id"]}

    return _upload


@pytest.fixture
def ask(client):
    async def _ask(pipeline_id: str, question: str, top_k: int = 3) -> dict:
        body = {
            "pipeline_id": pipeline_id,
            "q": question,
            "top_k": top_k,
            "mode": "fast",
            "options": {"rewrite": "off", "hyde": "off"},
        }
        return data_of(await client.post("/api/v1/query", json=body))

    return _ask


def data_of(response):
    """Unwrap the API envelope. Errors come back as HTTP 200, so check the body too."""
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "success", body
    return body["data"]

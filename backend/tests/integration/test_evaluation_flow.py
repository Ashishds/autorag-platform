"""Optimization loop on a real Postgres. The fake judge keeps the score in the improve band."""

from __future__ import annotations

import uuid

import pytest

from app.constants import MAX_IMPROVEMENT_ROUNDS
from app.db import get_pool
from tests.integration.conftest import data_of


@pytest.mark.parametrize(
    ("approval_mode", "evaluations"),
    [("auto", 1 + MAX_IMPROVEMENT_ROUNDS), ("mandatory_gate", 1)],
)
async def test_evaluation_run_is_bounded(
    client, create_pipeline, upload, approval_mode, evaluations
):
    pipeline_id = await create_pipeline(approval_mode=approval_mode, config={"top_k": 5})
    await upload(pipeline_id, "a.txt", b"The warranty lasts twenty four months.", "text/plain")

    run = data_of(await client.post("/api/v1/evaluate", json={"pipeline_id": pipeline_id}))
    assert run["status"] == "completed", run

    count = await get_pool().fetchval(
        "SELECT COUNT(*) FROM evaluations WHERE run_id = $1", uuid.UUID(run["run_id"])
    )
    assert count == evaluations
    pending = data_of(await client.get(f"/api/v1/experiments?pipeline_id={pipeline_id}"))
    assert len(pending) == (0 if approval_mode == "auto" else 1)

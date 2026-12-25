from __future__ import annotations

import base64

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAA"
    "AABJRU5ErkJggg=="
)


async def test_image_is_indexed_queried_and_served(client, create_pipeline, upload, ask):
    pipeline_id = await create_pipeline()
    job = await upload(pipeline_id, "pixel.png", PNG, "image/png")
    assert job["status"] == "completed", job
    assert job["chunk_count"] == 1

    served = await client.get(f"/api/v1/ingest/files/{job['document_id']}")
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/png"
    assert served.content == PNG

    result = await ask(pipeline_id, "screenshot image pixel", top_k=1)
    [source] = result["sources"]
    assert source["source_type"] == "image"
    assert source["media_path"] is not None
    assert source["document_id"] == job["document_id"]

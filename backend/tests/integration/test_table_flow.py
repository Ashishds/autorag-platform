from __future__ import annotations

import pytest


# Windows browsers send .csv files as application/vnd.ms-excel when Excel is installed.
@pytest.mark.parametrize("mime", ["text/csv", "application/vnd.ms-excel"])
async def test_csv_rows_are_grouped_and_retrievable(create_pipeline, upload, ask, mime):
    rows = [f"Widget {i},SKU-{i:03d},{15.0 + i},{200 + i}" for i in range(1, 13)]
    content = "\n".join(["Product,SKU,Price,Stock", *rows]).encode()

    pipeline_id = await create_pipeline()
    job = await upload(pipeline_id, "inventory.csv", content, mime)
    assert job["status"] == "completed", job
    assert job["chunk_count"] == 2  # 12 rows in groups of 10

    [source] = (await ask(pipeline_id, "Widget 11 price and stock", top_k=1))["sources"]
    assert source["source_type"] == "table"
    assert "Product | SKU | Price | Stock" in source["content"]
    assert "Widget 11 |" in source["content"]
    assert "Widget 1 |" not in source["content"]

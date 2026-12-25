"""Ingest -> chunk -> embed -> query, end to end on a real Postgres."""

from __future__ import annotations

import io

import docx

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


async def test_text_document_can_be_queried(create_pipeline, upload, ask):
    pipeline_id = await create_pipeline()
    job = await upload(
        pipeline_id,
        "test_doc.txt",
        b"AutoRAG is an autonomous Retrieval-Augmented Generation optimization platform.\n\n"
        b"The primary model used for completions is gpt-4o.",
        "text/plain",
    )
    assert job["status"] == "completed", job
    assert job["chunk_count"] > 0
    assert job["error"] is None

    result = await ask(pipeline_id, "What is the primary model used for completions?")
    assert "gpt-4o" in result["answer"]
    assert result["sources"][0]["document_id"] == job["document_id"]


async def test_question_outside_the_documents_is_refused(create_pipeline, upload, ask):
    pipeline_id = await create_pipeline()
    await upload(pipeline_id, "a.txt", b"The office opens at nine.", "text/plain")
    result = await ask(pipeline_id, "Who won the Nobel Prize mentioned in section 12?")
    assert "don't know" in result["answer"]


async def test_word_document_text_and_tables_are_indexed(create_pipeline, upload, ask):
    document = docx.Document()
    document.add_paragraph("Refunds are accepted within thirty days.")
    table = document.add_table(rows=2, cols=2)
    for cell, text in zip(table._cells, ["Region", "Manager", "Berlin", "Okafor"], strict=True):
        cell.text = text
    buffer = io.BytesIO()
    document.save(buffer)

    pipeline_id = await create_pipeline()
    job = await upload(pipeline_id, "policy.docx", buffer.getvalue(), DOCX_MIME)
    assert job["status"] == "completed", job

    assert "thirty days" in (await ask(pipeline_id, "Refunds accepted within days?"))["answer"]
    assert "Okafor" in (await ask(pipeline_id, "Berlin manager?"))["sources"][0]["content"]


async def test_unreadable_file_is_marked_failed_and_not_indexed(create_pipeline, upload, ask):
    pipeline_id = await create_pipeline()
    job = await upload(pipeline_id, "broken.docx", b"PK\x03\x04 not a real document", DOCX_MIME)
    assert job["status"] == "failed", job
    assert job["chunk_count"] == 0
    assert "broken.docx" in job["error"]
    assert (await ask(pipeline_id, "document"))["sources"] == []

"""Unreadable files must raise. Indexing their raw bytes fills the knowledge base with garbage."""

from __future__ import annotations

import io

import docx
import pytest

from app.chunkers.semantic import SemanticChunker
from app.exceptions import DocumentParseError
from app.parsers.base import DocumentBlock
from app.parsers.csv import CSVParser
from app.parsers.registry import ParserRegistry
from app.parsers.text import TextParser

ZIP_BYTES = b"PK\x03\x04\x14\x00\x00\x00 not a document"


@pytest.mark.parametrize(
    "filename",
    [
        "a.docx",
        "a.doc",
        "a.xlsx",
        "a.xls",
        "a.pdf",
        "a.csv",
        "a.html",
        "a.txt",
        "a.youtube",
        "a.bin",
    ],
)
async def test_unreadable_file_raises(filename):
    with pytest.raises(DocumentParseError, match=filename):
        await ParserRegistry().get_parser(filename).parse(ZIP_BYTES, filename)


async def test_docx_keeps_text_and_tables_in_order():
    document = docx.Document()
    document.add_paragraph("Before")
    table = document.add_table(rows=13, cols=2)
    for i, row in enumerate(table.rows):
        row.cells[0].text, row.cells[1].text = f"k{i}", f"v{i}"
    document.add_paragraph("After")
    buffer = io.BytesIO()
    document.save(buffer)

    blocks = await ParserRegistry().get_parser("a.docx").parse(buffer.getvalue(), "a.docx")
    assert [b.type for b in blocks] == ["text", "table", "table", "text"]
    assert blocks[1].content.startswith("| k0 | v0 |\n| --- | --- |\n| k1 | v1 |")
    assert blocks[2].content.startswith("| k0 | v0 |") and "k12" in blocks[2].content


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "latin-1"])
async def test_text_encodings_are_still_read(encoding):
    [block] = await TextParser().parse("Caf\u00e9 menu".encode(encoding), "a.txt")
    assert block.content == "Caf\u00e9 menu"


def test_extension_wins_over_browser_mime_type():
    parser = ParserRegistry().get_parser("data.csv", "application/vnd.ms-excel")
    assert isinstance(parser, CSVParser)


def test_chunk_index_is_unique_across_pages():
    pages = [DocumentBlock(type="text", content=f"Page {i}", page_number=i) for i in (1, 2, 3)]
    assert [c.chunk_index for c in SemanticChunker().chunk(pages)] == [0, 1, 2]

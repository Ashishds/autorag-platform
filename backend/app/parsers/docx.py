from __future__ import annotations

import io

import docx
from docx.table import Table

from app.exceptions import DocumentParseError
from app.parsers.base import DocumentBlock

ROWS_PER_BLOCK = 10


def _table_blocks(table: Table) -> list[DocumentBlock]:
    """Markdown tables of up to ROWS_PER_BLOCK rows, each repeating the header."""
    rows = [[" ".join(cell.text.split()) for cell in row.cells] for row in table.rows]
    rows = [row for row in rows if any(row)]
    if not rows:
        return []

    header = [f"| {' | '.join(rows[0])} |", f"| {' | '.join(['---'] * len(rows[0]))} |"]
    body = [f"| {' | '.join(row)} |" for row in rows[1:]]
    return [
        DocumentBlock(
            type="table",
            content="\n".join(header + body[i : i + ROWS_PER_BLOCK]),
            page_number=1,
        )
        for i in range(0, max(len(body), 1), ROWS_PER_BLOCK)
    ]


class DOCXParser:
    async def parse(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: str | None = None,
        storage_path: str | None = None,
    ) -> list[DocumentBlock]:
        try:
            document = docx.Document(io.BytesIO(file_bytes))
        except Exception as exc:
            raise DocumentParseError(
                f"{filename} is not a readable .docx file. Save older .doc files as .docx first."
            ) from exc

        blocks: list[DocumentBlock] = []
        paragraphs: list[str] = []

        def flush() -> None:
            if paragraphs:
                blocks.append(
                    DocumentBlock(type="text", content="\n\n".join(paragraphs), page_number=1)
                )
                paragraphs.clear()

        for item in document.iter_inner_content():
            if isinstance(item, Table):
                flush()
                blocks.extend(_table_blocks(item))
            elif item.text.strip():
                paragraphs.append(item.text)
        flush()
        return blocks

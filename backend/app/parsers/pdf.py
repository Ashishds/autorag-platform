from __future__ import annotations

import io

import pdfplumber
import pypdf

from app.exceptions import DocumentParseError
from app.logging_config import log
from app.parsers.base import DocumentBlock


class PDFParser:
    async def parse(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: str | None = None,
        storage_path: str | None = None,
    ) -> list[DocumentBlock]:
        blocks = []

        # 1. Extract text page-by-page
        try:
            reader = pypdf.PdfReader(io.BytesIO(file_bytes), strict=False)
            for page_idx, page in enumerate(reader.pages):
                text = page.extract_text()
                if text and text.strip():
                    blocks.append(
                        DocumentBlock(type="text", content=text, page_number=page_idx + 1)
                    )
        except Exception as exc:
            raise DocumentParseError(f"{filename} is not a readable PDF: {exc}") from exc

        # 2. Extract tables page-by-page using pdfplumber
        try:
            pdf_file = io.BytesIO(file_bytes)
            with pdfplumber.open(pdf_file) as pdf:
                for page_idx, table_page in enumerate(pdf.pages):
                    extracted_tables = table_page.extract_tables()
                    for table in extracted_tables:
                        clean_rows = []
                        for raw in table:
                            if any(c is not None for c in raw):
                                clean_rows.append(
                                    [str(c).strip() if c is not None else "" for c in raw]
                                )

                        if not clean_rows:
                            continue

                        headers = clean_rows[0]
                        if not headers or all(h == "" for h in headers):
                            continue

                        data_rows = clean_rows[1:]
                        if not data_rows:
                            separator = " | ".join(["---"] * len(headers))
                            markdown_table = f"| {' | '.join(headers)} |\n| {separator} |"
                            blocks.append(
                                DocumentBlock(
                                    type="table",
                                    content=markdown_table,
                                    page_number=page_idx + 1,
                                    media_path=storage_path,
                                )
                            )
                            continue

                        chunk_size = 10
                        for idx in range(0, len(data_rows), chunk_size):
                            chunk_data = data_rows[idx : idx + chunk_size]

                            lines = []
                            lines.append("| " + " | ".join(headers) + " |")
                            lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
                            for r in chunk_data:
                                padded_row = list(r)
                                if len(padded_row) < len(headers):
                                    padded_row += [""] * (len(headers) - len(padded_row))
                                elif len(padded_row) > len(headers):
                                    padded_row = padded_row[: len(headers)]
                                lines.append("| " + " | ".join(padded_row) + " |")

                            markdown_table = "\n".join(lines)
                            blocks.append(
                                DocumentBlock(
                                    type="table",
                                    content=markdown_table,
                                    page_number=page_idx + 1,
                                    media_path=storage_path,
                                )
                            )
        except Exception as exc:  # noqa: BLE001 - text is already extracted
            log.warning("pdf_table_extraction_failed", error_type=type(exc).__name__)

        return blocks

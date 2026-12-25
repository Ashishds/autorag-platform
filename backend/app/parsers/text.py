from __future__ import annotations

from app.parsers.base import DocumentBlock, decode_text


class TextParser:
    async def parse(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: str | None = None,
        storage_path: str | None = None,
    ) -> list[DocumentBlock]:
        text = decode_text(file_bytes, filename)

        return [DocumentBlock(type="text", content=text, page_number=1)]

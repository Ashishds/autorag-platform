from __future__ import annotations

import codecs
from dataclasses import dataclass, field
from typing import Protocol

from app.exceptions import DocumentParseError


@dataclass
class DocumentBlock:
    type: str  # "text" | "table" | "figure" | "image"
    content: str
    page_number: int | None = None
    media_path: str | None = None
    metadata: dict = field(default_factory=dict)


def decode_text(file_bytes: bytes, filename: str) -> str:
    """Decode a text file. Raises DocumentParseError for binary content."""
    if file_bytes.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        try:
            return file_bytes.decode("utf-16")
        except UnicodeDecodeError as exc:
            raise DocumentParseError(f"{filename} is not valid UTF-16 text") from exc
    if b"\x00" in file_bytes:
        raise DocumentParseError(f"{filename} is a binary file, not text")
    try:
        return file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1")


class DocumentParser(Protocol):
    async def parse(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: str | None = None,
        storage_path: str | None = None,
    ) -> list[DocumentBlock]:
        """Parse raw file bytes into a list of typed DocumentBlocks."""
        ...

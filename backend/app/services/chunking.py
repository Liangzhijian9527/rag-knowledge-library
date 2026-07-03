from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ParsedSection:
    content: str
    page: int | None = None
    heading: str | None = None


@dataclass
class Chunk:
    content: str
    page: int | None = None
    heading: str | None = None


def split_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 150) -> list[str]:
    compact = "\n\n".join(part.strip() for part in text.split("\n\n") if part.strip())
    if not compact:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(compact):
        end = min(start + chunk_size, len(compact))
        window = compact[start:end]
        if end < len(compact):
            paragraph_break = window.rfind("\n\n")
            if paragraph_break > chunk_size // 2:
                end = start + paragraph_break
                window = compact[start:end]
        chunks.append(window.strip())
        if end >= len(compact):
            break
        start = max(0, end - chunk_overlap)
    return [chunk for chunk in chunks if chunk]


def chunk_sections(sections: list[ParsedSection], chunk_size: int, chunk_overlap: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section in sections:
        for content in split_text(section.content, chunk_size, chunk_overlap):
            chunks.append(Chunk(content=content, page=section.page, heading=section.heading))
    return chunks

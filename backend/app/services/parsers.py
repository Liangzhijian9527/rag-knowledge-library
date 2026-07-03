from __future__ import annotations

from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader

from app.services.chunking import ParsedSection


def parse_pdf(path: str) -> list[ParsedSection]:
    reader = PdfReader(path)
    sections: list[ParsedSection] = []
    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            sections.append(ParsedSection(content=text, page=index))
    return sections


def parse_markdown(path: str) -> list[ParsedSection]:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    sections: list[ParsedSection] = []
    current_heading: str | None = None
    buffer: list[str] = []
    for line in text.splitlines():
        if line.startswith("#"):
            if buffer:
                sections.append(ParsedSection(content="\n".join(buffer), heading=current_heading))
                buffer = []
            current_heading = line.lstrip("#").strip() or None
        buffer.append(line)
    if buffer:
        sections.append(ParsedSection(content="\n".join(buffer), heading=current_heading))
    return sections


def parse_web(url: str) -> tuple[str, list[ParsedSection]]:
    response = httpx.get(url, timeout=20, follow_redirects=True)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    title = (soup.title.string.strip() if soup.title and soup.title.string else url)[:300]
    text = soup.get_text("\n")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return title, [ParsedSection(content="\n".join(lines), heading=title)]

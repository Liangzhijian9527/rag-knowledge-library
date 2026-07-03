from app.services.chunking import ParsedSection, chunk_sections, split_text


def test_split_text_uses_overlap():
    chunks = split_text("a" * 1200, chunk_size=500, chunk_overlap=100)

    assert len(chunks) == 3
    assert chunks[1].startswith("a")
    assert len(chunks[0]) == 500


def test_chunk_sections_keeps_source_metadata():
    chunks = chunk_sections([ParsedSection(content="hello world", page=2, heading="Intro")], 1000, 150)

    assert len(chunks) == 1
    assert chunks[0].page == 2
    assert chunks[0].heading == "Intro"


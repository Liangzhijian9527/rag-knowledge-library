from pathlib import Path
from datetime import datetime, timezone

from app.models import Document, DocumentChunk


def make_document(**overrides):
    data = {
        "id": "doc_1",
        "knowledge_base_id": "kb_1",
        "title": "Document",
        "source_type": "markdown",
        "status": "completed",
        "error_message": "",
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    data.update(overrides)
    return Document(**data)


def test_document_content_reads_markdown_source_and_orders_chunks(tmp_path):
    from app.rag_service import get_document_content

    source = tmp_path / "policy.md"
    source.write_text("# Title\nMarkdown source", encoding="utf-8")
    document = make_document(
        id="doc_md",
        title="policy",
        source_type="markdown",
        file_path=str(source),
    )
    chunks = [
        DocumentChunk(
            id="chunk_2",
            knowledge_base_id="kb_1",
            document_id="doc_md",
            content="second",
            chunk_index=1,
            heading="B",
            qdrant_point_id="point_2",
        ),
        DocumentChunk(
            id="chunk_1",
            knowledge_base_id="kb_1",
            document_id="doc_md",
            content="first",
            chunk_index=0,
            page=3,
            heading="A",
            qdrant_point_id="point_1",
        ),
    ]

    class FakeDb:
        def get(self, _model, document_id):
            assert document_id == "doc_md"
            return document

        def scalars(self, _statement):
            return iter(chunks)

    result = get_document_content(FakeDb(), "doc_md")

    assert result.source_available is True
    assert result.source_message == ""
    assert result.source_content == "# Title\nMarkdown source"
    assert [chunk.id for chunk in result.chunks] == ["chunk_1", "chunk_2"]
    assert result.chunks[0].page == 3
    assert result.chunks[0].heading == "A"


def test_document_content_reports_missing_legacy_web_snapshot():
    from app.rag_service import get_document_content

    document = make_document(
        id="doc_web",
        title="https://example.com",
        source_type="web",
        source_url="https://example.com",
    )

    class FakeDb:
        def get(self, _model, document_id):
            assert document_id == "doc_web"
            return document

        def scalars(self, _statement):
            return iter([])

    result = get_document_content(FakeDb(), "doc_web")

    assert result.source_available is False
    assert result.source_content == ""
    assert result.source_message == "该历史记录没有保存网页快照"
    assert result.chunks == []


def test_document_content_reads_web_snapshot(tmp_path):
    from app.rag_service import get_document_content

    snapshot = tmp_path / "doc_web.txt"
    snapshot.write_text("Captured web text", encoding="utf-8")
    document = make_document(
        id="doc_web",
        title="Web",
        source_type="web",
        source_url="https://example.com",
        file_path=str(snapshot),
    )

    class FakeDb:
        def get(self, _model, document_id):
            assert document_id == "doc_web"
            return document

        def scalars(self, _statement):
            return iter([])

    result = get_document_content(FakeDb(), "doc_web")

    assert result.source_available is True
    assert result.source_message == ""
    assert result.source_content == "Captured web text"


def test_write_web_snapshot_stores_text_under_storage_web(tmp_path, monkeypatch):
    from app import rag_service

    monkeypatch.setattr(rag_service.settings, "storage_dir", str(tmp_path))

    path = rag_service.write_web_snapshot("kb_1", "doc_1", "Snapshot text")

    assert path == str(Path(tmp_path) / "web" / "kb_1" / "doc_1.txt")
    assert Path(path).read_text(encoding="utf-8") == "Snapshot text"

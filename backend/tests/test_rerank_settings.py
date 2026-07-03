from types import SimpleNamespace


def test_settings_public_includes_rerank_status_without_api_key():
    from app.settings_service import settings_to_public

    public = settings_to_public(
        SimpleNamespace(
            embedding_base_url="https://embedding.example.test",
            embedding_api_key="embedding-secret",
            embedding_model="embedding-model",
            embedding_dimensions=1024,
            chunk_size=1000,
            chunk_overlap=150,
            rag_api_key="rag-secret",
            rerank_enabled=True,
            rerank_base_url="https://rerank.example.test",
            rerank_api_key="rerank-secret",
            rerank_model="rerank-model",
        )
    )

    data = public.model_dump()

    assert data["rerank_enabled"] is True
    assert data["rerank_base_url"] == "https://rerank.example.test"
    assert data["rerank_model"] == "rerank-model"
    assert data["has_rerank_api_key"] is True
    assert "rerank_api_key" not in data


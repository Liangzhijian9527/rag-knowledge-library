from app.tasks import stage_error_message


def test_stage_error_message_adds_embedding_context_for_404():
    message = stage_error_message("Embedding", RuntimeError("Error code: 404 - model not found"))

    assert message == "Embedding failed: model endpoint returned 404"


def test_stage_error_message_adds_web_fetch_context_for_404():
    message = stage_error_message("Web fetch", RuntimeError("Client error '404 Not Found' for url"))

    assert message == "Web fetch failed: URL returned 404"


def test_stage_error_message_adds_qdrant_context():
    message = stage_error_message("Qdrant upsert", RuntimeError("connection refused"))

    assert message == "Qdrant upsert failed: connection refused"


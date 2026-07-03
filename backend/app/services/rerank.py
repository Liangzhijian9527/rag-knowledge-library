from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.models import AppSettings


class RerankServiceError(RuntimeError):
    pass


@dataclass
class RerankItem:
    index: int
    score: float


@dataclass
class RerankDiagnostic:
    ok: bool
    base_url: str
    model: str
    returned_results: int = 0
    error_message: str = ""


def is_rerank_configured(app_settings: AppSettings) -> bool:
    return bool(
        getattr(app_settings, "rerank_enabled", False)
        and getattr(app_settings, "rerank_base_url", "")
        and getattr(app_settings, "rerank_api_key", "")
        and getattr(app_settings, "rerank_model", "")
    )


def normalize_rerank_error(exc: Exception) -> str:
    message = str(exc).strip() or exc.__class__.__name__
    if message.startswith("Rerank failed:"):
        return message
    lower_message = message.lower()
    if "404" in lower_message:
        return "Rerank failed: model endpoint returned 404"
    if "401" in lower_message or "unauthorized" in lower_message:
        return "Rerank failed: API key is invalid or unauthorized"
    if "403" in lower_message or "forbidden" in lower_message:
        return "Rerank failed: API key does not have permission"
    if "timeout" in lower_message:
        return "Rerank failed: request timed out"
    return f"Rerank failed: {message}"


def build_rerank_request(query: str, documents: list[str], app_settings: AppSettings) -> tuple[str, dict]:
    base_url = app_settings.rerank_base_url.rstrip("/")
    if "dashscope.aliyuncs.com" in base_url:
        return (
            "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank",
            {
                "model": app_settings.rerank_model,
                "input": {"query": query, "documents": documents},
                "parameters": {"return_documents": False},
            },
        )
    return base_url + "/rerank", {"model": app_settings.rerank_model, "query": query, "documents": documents}


def extract_raw_results(data: object) -> object:
    if not isinstance(data, dict):
        return None
    raw_results = data.get("results")
    if raw_results is not None:
        return raw_results
    raw_results = data.get("data")
    if raw_results is not None:
        return raw_results
    output = data.get("output")
    if isinstance(output, dict):
        return output.get("results")
    return None


def rerank_documents(query: str, documents: list[str], app_settings: AppSettings) -> list[RerankItem]:
    if not documents:
        return []
    url, payload = build_rerank_request(query, documents, app_settings)
    headers = {"Authorization": f"Bearer {app_settings.rerank_api_key}"}
    try:
        response = httpx.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        raw_results = extract_raw_results(data)
        if not isinstance(raw_results, list):
            raise ValueError("response missing results")
        results = []
        for item in raw_results:
            if not isinstance(item, dict):
                continue
            index = item.get("index")
            score = item.get("relevance_score", item.get("score"))
            if index is None or score is None:
                continue
            results.append(RerankItem(index=int(index), score=float(score)))
        if not results:
            raise ValueError("response contains no rerank scores")
        return results
    except Exception as exc:
        raise RerankServiceError(normalize_rerank_error(exc)) from exc


def test_rerank_connection(app_settings: AppSettings) -> RerankDiagnostic:
    try:
        results = rerank_documents(
            "subscription fee after trial",
            [
                "Why is there a subscription fee after the trial?",
                "How do I change my account password?",
            ],
            app_settings,
        )
    except Exception as exc:
        message = str(exc) if isinstance(exc, RerankServiceError) else normalize_rerank_error(exc)
        return RerankDiagnostic(
            ok=False,
            base_url=app_settings.rerank_base_url,
            model=app_settings.rerank_model,
            error_message=message,
        )
    return RerankDiagnostic(
        ok=True,
        base_url=app_settings.rerank_base_url,
        model=app_settings.rerank_model,
        returned_results=len(results),
    )

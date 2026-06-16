from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx

from .config import get_settings
from .kiwix_client import KiwixClient
from .models import Article, ChatRequest, ChatResponse, SearchResult
from .ollama_client import OllamaClient
from .rag import build_context, build_search_queries, fallback_answer

settings = get_settings()
kiwix = KiwixClient(settings.kiwix_base_url, settings.cache_dir, settings.request_timeout_seconds)
ollama = OllamaClient(settings.ollama_base_url, settings.ollama_model, settings.request_timeout_seconds)

app = FastAPI(title=settings.portal_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, object]:
    kiwix_ready = await kiwix.health()
    ollama_ready = await ollama.health()
    return {
        "portal": settings.portal_name,
        "kiwix_ready": kiwix_ready,
        "ollama_ready": ollama_ready,
        "ollama_model": settings.ollama_model,
    }


@app.get("/search", response_model=list[SearchResult])
async def search(q: str = Query(..., min_length=2), limit: int = Query(8, ge=1, le=20)) -> list[SearchResult]:
    return await kiwix.search(q, limit=limit)


@app.get("/article", response_model=Article)
async def article(url: str = Query(..., min_length=2)) -> Article:
    try:
        return await kiwix.article(url)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail="No se pudo cargar el articulo local") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Kiwix no esta disponible") from exc


@app.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    top_k = payload.top_k or settings.chat_top_k
    results_by_url: dict[str, SearchResult] = {}
    for query in build_search_queries(payload.question):
        for result in await kiwix.search(query, limit=max(top_k * 2, 8)):
            results_by_url.setdefault(result.url, result)
        if len(results_by_url) >= top_k:
            break

    results = list(results_by_url.values())[:top_k]

    articles: list[Article] = []
    for result in results:
        try:
            articles.append(await kiwix.article(result.url))
        except httpx.HTTPError:
            continue

    context, sources = build_context(articles)
    ollama_ready = await ollama.health()

    if not context:
        answer = fallback_answer(payload.question, results, sources, ollama_ready)
        return ChatResponse(answer=answer, sources=sources, model=settings.ollama_model, offline_ready=False)

    if not ollama_ready:
        answer = fallback_answer(payload.question, results, sources, ollama_ready)
        return ChatResponse(answer=answer, sources=sources, model=settings.ollama_model, offline_ready=False)

    try:
        answer = await ollama.chat(payload.question, context)
    except httpx.HTTPError:
        answer = fallback_answer(payload.question, results, sources, ollama_ready=True)
        return ChatResponse(answer=answer, sources=sources, model=settings.ollama_model, offline_ready=False)

    return ChatResponse(answer=answer, sources=sources, model=settings.ollama_model, offline_ready=True)


@app.exception_handler(Exception)
async def unexpected_error(_: object, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(exc)})

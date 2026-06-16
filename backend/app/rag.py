import re

from .models import Article, ChatSource, SearchResult

STOPWORDS = {
    "como",
    "cual",
    "cuales",
    "cuando",
    "dame",
    "del",
    "dos",
    "donde",
    "ejemplo",
    "ejemplos",
    "el",
    "ella",
    "ellos",
    "en",
    "es",
    "esta",
    "este",
    "esto",
    "explica",
    "explicame",
    "haz",
    "la",
    "las",
    "los",
    "para",
    "por",
    "que",
    "quien",
    "resume",
    "sobre",
    "son",
    "una",
    "unas",
    "uno",
    "unos",
    "viñeta",
    "viñetas",
}


def build_context(articles: list[Article], max_chars_per_article: int = 2200) -> tuple[str, list[ChatSource]]:
    blocks: list[str] = []
    sources: list[ChatSource] = []

    for index, article in enumerate(articles, start=1):
        excerpt = _first_meaningful_text(article.text, max_chars_per_article)
        if not excerpt:
            continue
        blocks.append(f"[Fuente {index}: {article.title}]\n{excerpt}")
        sources.append(ChatSource(title=article.title, url=article.url, excerpt=excerpt[:420]))

    return "\n\n".join(blocks), sources


def fallback_answer(question: str, results: list[SearchResult], sources: list[ChatSource], ollama_ready: bool) -> str:
    if not sources:
        return (
            "No encontré artículos locales suficientes para responder. "
            "Verifica que el archivo ZIM esté cargado en Kiwix y prueba con términos más generales."
        )

    reason = "Ollama no respondió" if ollama_ready else "Ollama no está disponible"
    titles = ", ".join(source.title for source in sources[:3])
    return (
        f"{reason}, así que preparé una respuesta de búsqueda guiada. "
        f"Para la pregunta \"{question}\", revisa primero estas fuentes locales: {titles}. "
        "Abre las citas para leer el texto completo en Wikipedia offline."
    )


def rank_results(results: list[SearchResult], query: str, limit: int) -> list[SearchResult]:
    terms = {term.lower() for term in re.findall(r"\w{3,}", query, flags=re.UNICODE)}

    def score(result: SearchResult) -> tuple[int, int]:
        haystack = f"{result.title} {result.snippet}".lower()
        matches = sum(1 for term in terms if term in haystack)
        title_bonus = 2 if any(term in result.title.lower() for term in terms) else 0
        return matches + title_bonus, -len(result.title)

    return sorted(results, key=score, reverse=True)[:limit]


def build_search_queries(question: str) -> list[str]:
    words = re.findall(r"[\wáéíóúÁÉÍÓÚñÑ-]{2,}", question, flags=re.UNICODE)
    acronyms = [word for word in words if word.isupper() and len(word) <= 8]
    keywords = [word for word in words if word.lower() not in STOPWORDS and len(word) > 2]

    queries: list[str] = []
    queries.extend(acronyms)
    if keywords:
        queries.append(" ".join(keywords[:5]))
    if len(keywords) > 1:
        queries.extend(keywords[:3])
    queries.append(question)
    return _unique([query.strip() for query in queries if query.strip()])


def _first_meaningful_text(text: str, max_chars: int) -> str:
    lines = [line.strip() for line in text.splitlines() if len(line.strip()) > 40]
    compact = " ".join(lines)
    compact = re.sub(r"\s+", " ", compact).strip()
    return compact[:max_chars]


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        key = value.lower()
        if key not in seen:
            result.append(value)
            seen.add(key)
    return result

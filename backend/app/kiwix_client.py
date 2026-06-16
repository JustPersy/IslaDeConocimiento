import hashlib
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from .models import Article, SearchResult


class KiwixClient:
    def __init__(self, base_url: str, cache_dir: Path, timeout: float) -> None:
        self.base_url = base_url.rstrip("/")
        self.cache_dir = cache_dir
        self.timeout = timeout

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(f"{self.base_url}/")
                return response.status_code < 500
        except httpx.HTTPError:
            return False

    async def search(self, query: str, limit: int = 8) -> list[SearchResult]:
        query = query.strip()
        if not query:
            return []

        candidates = [
            f"{self.base_url}/search?pattern={quote(query)}",
            f"{self.base_url}/search?content=all&pattern={quote(query)}",
            f"{self.base_url}/?pattern={quote(query)}",
        ]

        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            for url in candidates:
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                except httpx.HTTPError:
                    continue

                parsed_results = self._parse_search_results(response.text, max(limit * 3, 20))
                direct_result = await self._direct_title_result(client, query, parsed_results)
                results = self._rank_search_results(_prepend_unique(direct_result, parsed_results), query, limit)
                if results:
                    return results

        return []

    async def _direct_title_result(
        self,
        client: httpx.AsyncClient,
        query: str,
        parsed_results: list[SearchResult],
    ) -> SearchResult | None:
        if not parsed_results:
            return None

        prefix = parsed_results[0].url.rsplit("/", 1)[0]
        slugs = _title_slugs(query)
        for slug in slugs:
            candidate_url = f"{prefix}/{quote(slug, safe='')}"
            try:
                response = await client.get(urljoin(self.base_url + "/", candidate_url.lstrip("/")))
                if response.status_code != 200:
                    continue
            except httpx.HTTPError:
                continue

            title, text = self._extract_article_text(response.text, candidate_url)
            if not text or title.lower().startswith("welcome to kiwix"):
                continue
            return SearchResult(title=title, url=candidate_url, snippet=_first_sentence(text))

        return None

    async def article(self, url: str) -> Article:
        safe_url = self._normalize_article_url(url)
        cache_path = self._cache_path(safe_url)
        if cache_path.exists():
            return Article.model_validate_json(cache_path.read_text(encoding="utf-8"))

        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            response = await client.get(urljoin(self.base_url + "/", safe_url.lstrip("/")))
            response.raise_for_status()

        title, text = self._extract_article_text(response.text, safe_url)
        article = Article(title=title, url=safe_url, text=text, cached=False)
        cache_path.write_text(article.model_dump_json(indent=2), encoding="utf-8")
        return article

    def _parse_search_results(self, html: str, limit: int) -> list[SearchResult]:
        soup = BeautifulSoup(html, "html.parser")
        results: list[SearchResult] = []
        seen: set[str] = set()

        for anchor in soup.find_all("a", href=True):
            href = str(anchor["href"])
            title = anchor.get_text(" ", strip=True)
            if not title or not self._looks_like_article(href):
                continue

            normalized = self._normalize_article_url(href)
            if normalized in seen:
                continue

            parent_text = anchor.parent.get_text(" ", strip=True) if anchor.parent else ""
            snippet = parent_text.replace(title, "", 1).strip()
            results.append(SearchResult(title=title, url=normalized, snippet=snippet[:240]))
            seen.add(normalized)
            if len(results) >= limit:
                break

        return results

    def _extract_article_text(self, html: str, fallback_url: str) -> tuple[str, str]:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "form"]):
            tag.decompose()

        title = ""
        heading = soup.find(["h1", "title"])
        if heading:
            title = heading.get_text(" ", strip=True)
        if not title:
            title = fallback_url.rstrip("/").split("/")[-1].replace("_", " ")

        main = soup.find("main") or soup.find("article") or soup.body or soup
        text = main.get_text("\n", strip=True)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        return title, text[:18000]

    def _normalize_article_url(self, href: str) -> str:
        parsed = urlparse(href)
        if parsed.scheme and parsed.netloc:
            path = parsed.path
        else:
            path = href
        path = path.split("#", 1)[0]
        path = path.split("?", 1)[0]
        return "/" + path.lstrip("/")

    def _looks_like_article(self, href: str) -> bool:
        if href.startswith("#") or href.startswith("javascript:"):
            return False
        if "/content/" not in href:
            return False
        blocked = ("/search", "/skin/", "/-/", "/assets/", ".css", ".js", ".png", ".jpg", ".svg")
        if any(token in href for token in blocked):
            return False
        return "/" in href and len(href.strip("/")) > 1

    def _rank_search_results(self, results: list[SearchResult], query: str, limit: int) -> list[SearchResult]:
        normalized_query = _normalize_text(query)
        query_terms = [term for term in re.findall(r"\w+", normalized_query) if len(term) > 2]
        internal_prefixes = (
            "anexo:",
            "categoria:",
            "plantilla:",
            "archivo:",
            "wikipedia:",
            "ayuda:",
            "portal:",
            "discusion:",
            "usuario:",
        )

        def score(index_result: tuple[int, SearchResult]) -> tuple[int, int]:
            index, result = index_result
            title = _normalize_text(result.title)
            slug = _normalize_text(unquote(result.url.rsplit("/", 1)[-1]).replace("_", " "))
            snippet = _normalize_text(result.snippet)
            value = 0

            if title == normalized_query or slug == normalized_query:
                value += 200
            if title.startswith(normalized_query):
                value += 80
            if normalized_query in title:
                value += 45
            if normalized_query in slug:
                value += 35
            value += sum(8 for term in query_terms if term in title)
            value += sum(2 for term in query_terms if term in snippet)

            if title.startswith(internal_prefixes):
                value -= 120
            if title.startswith("anexo "):
                value -= 70
            if "desambiguacion" in title:
                value -= 25

            value -= min(len(title), 120) // 30
            return value, -index

        ranked = sorted(enumerate(results), key=score, reverse=True)
        return [result for _, result in ranked[:limit]]

    def _cache_path(self, url: str) -> Path:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.json"


def _normalize_text(value: str) -> str:
    text = unicodedata.normalize("NFKD", value)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", text.lower()).strip()


def _title_slugs(query: str) -> list[str]:
    clean = re.sub(r"\s+", " ", query.strip())
    if not clean:
        return []
    base = clean.replace(" ", "_")
    titled = "_".join(word[:1].upper() + word[1:] for word in clean.split(" "))
    return _unique_strings([base, titled, base.capitalize()])


def _first_sentence(text: str) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    return compact[:240]


def _prepend_unique(first: SearchResult | None, results: list[SearchResult]) -> list[SearchResult]:
    merged = []
    seen = set()
    for result in ([first] if first else []) + results:
        if not result or result.url in seen:
            continue
        merged.append(result)
        seen.add(result.url)
    return merged


def _unique_strings(values: list[str]) -> list[str]:
    seen = set()
    result = []
    for value in values:
        if value not in seen:
            result.append(value)
            seen.add(value)
    return result

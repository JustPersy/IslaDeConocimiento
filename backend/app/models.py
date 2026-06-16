from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str = ""


class Article(BaseModel):
    title: str
    url: str
    text: str
    cached: bool = False


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    top_k: int | None = Field(default=None, ge=1, le=10)


class ChatSource(BaseModel):
    title: str
    url: str
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource]
    model: str
    offline_ready: bool

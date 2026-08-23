from functools import lru_cache

from app.config import get_settings
from app.rag.service import RAGService


@lru_cache
def get_rag_service() -> RAGService:
    return RAGService(get_settings())


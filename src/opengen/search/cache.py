"""
Persistent L2 Disk Cache for Search Results.
Prevents redundant external network queries and enforces configurable TTLs.
"""
import hashlib
import json
import logging
import time
from pathlib import Path
from typing import Optional, List
from opengen.config import settings
from opengen.search.models import SearchResultItem

logger = logging.getLogger(__name__)


class SearchCache:
    """Manages immutable, file-backed search cache entries under cache/search/."""

    DEFAULT_TTL_SECONDS = 86400  # 24 Hours

    @classmethod
    def _cache_dir(cls) -> Path:
        d = settings.CACHE_DIR / "search"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @classmethod
    def compute_hash(cls, query: str, search_type: str = "general", target_site: Optional[str] = None) -> str:
        key_str = f"{query.strip().lower()}|{search_type.lower()}|{str(target_site).lower()}"
        return hashlib.sha256(key_str.encode("utf-8")).hexdigest()

    @classmethod
    def get(cls, query_hash: str, ttl_seconds: Optional[int] = None) -> Optional[List[SearchResultItem]]:
        cache_file = cls._cache_dir() / f"{query_hash}.json"
        if not cache_file.exists():
            return None

        ttl = ttl_seconds if ttl_seconds is not None else cls.DEFAULT_TTL_SECONDS
        try:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
            timestamp = data.get("timestamp", 0)
            if time.time() - timestamp > ttl:
                logger.info(f"Search cache entry {query_hash[:12]} expired (TTL: {ttl}s)")
                return None

            items = [SearchResultItem(**item) for item in data.get("results", [])]
            logger.info(f"Retrieved {len(items)} search results from L2 cache ({query_hash[:12]})")
            return items
        except Exception as e:
            logger.warning(f"Error reading search cache {query_hash[:12]}: {e}")
            return None

    @classmethod
    def set(cls, query_hash: str, results: List[SearchResultItem]) -> None:
        cache_file = cls._cache_dir() / f"{query_hash}.json"
        try:
            payload = {
                "timestamp": time.time(),
                "query_hash": query_hash,
                "results": [r.model_dump() for r in results]
            }
            cache_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            logger.info(f"Cached {len(results)} search results into L2 store ({query_hash[:12]})")
        except Exception as e:
            logger.warning(f"Failed to persist search cache {query_hash[:12]}: {e}")

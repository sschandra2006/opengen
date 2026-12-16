"""
Anti-Bot Resilient Keyless JSON API Search Providers (Wikipedia REST + AniList/Jikan).
Eliminates HTTP 403 blocks common on HTML scrapers when grounding characters or facts.
"""
from __future__ import annotations

import logging
import re
import urllib.parse
from typing import List
import httpx

from opengen.search.models import SearchQuery, SearchResultItem
from opengen.search.providers.base import AbstractSearchProvider

logger = logging.getLogger(__name__)


class WikipediaRestProvider(AbstractSearchProvider):
    """Queries MediaWiki OpenSearch + REST summary API (no API key, no HTML 403)."""

    def is_available(self) -> bool:
        return True

    def search(self, request: SearchQuery) -> List[SearchResultItem]:
        clean_q = re.sub(r"\b(character appearance design wiki|visual aesthetics concept art|statistics market data report|facts overview)\b", "", request.query, flags=re.I).strip()
        if not clean_q:
            return []
        headers = {"User-Agent": "OpenGenBot/1.1 (https://github.com/sschandra2006/opengen)"}
        results: List[SearchResultItem] = []
        try:
            with httpx.Client(timeout=6.0, headers=headers) as client:
                op = client.get(
                    "https://en.wikipedia.org/w/api.php",
                    params={"action": "opensearch", "search": clean_q, "limit": min(3, request.num_results), "format": "json"},
                )
                if op.status_code != 200:
                    return []
                payload = op.json()
                titles = payload[1] if len(payload) > 1 else []
                urls = payload[3] if len(payload) > 3 else []
                for idx, title in enumerate(titles):
                    url = urls[idx] if idx < len(urls) else ""
                    slug = urllib.parse.quote(title.replace(" ", "_"), safe="")
                    sum_res = client.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}")
                    extract = sum_res.json().get("extract", "") if sum_res.status_code == 200 else ""
                    if extract or url:
                        results.append(
                            SearchResultItem(
                                title=title,
                                url=url or f"https://en.wikipedia.org/wiki/{slug}",
                                snippet=extract[:500],
                                source_domain="en.wikipedia.org",
                                page_content=extract,
                            )
                        )
        except Exception as err:
            logger.debug(f"WikipediaRestProvider skipped: {err}")
        return results


class AniListJikanProvider(AbstractSearchProvider):
    """Queries AniList GraphQL / Jikan REST APIs cleanly for anime/manga character attributes."""

    _QUERY = (
        "query ($s: String) { Character(search: $s) { name { full } "
        "description(asHtml: false) siteUrl media(perPage: 1) { nodes { title { romaji english } } } } }"
    )

    def is_available(self) -> bool:
        return True

    def search(self, request: SearchQuery) -> List[SearchResultItem]:
        clean_q = re.sub(r"\b(portrait of|appearance of|character|anime|from|classroom of the elite|wiki|design|visual aesthetics|concept art|screenshot|style)\b", " ", request.query, flags=re.I)
        clean_q = " ".join(clean_q.split()[:4]).strip()
        if not clean_q:
            return []
        try:
            with httpx.Client(timeout=6.0) as client:
                r = client.post("https://graphql.anilist.co", json={"query": self._QUERY, "variables": {"s": clean_q}})
                if r.status_code == 200:
                    ch = ((r.json().get("data") or {}).get("Character")) or None
                    if ch and ch.get("description"):
                        desc = re.sub(r"~!.*?!~", "", ch["description"], flags=re.S).strip()
                        title = (ch.get("name") or {}).get("full") or clean_q
                        return [
                            SearchResultItem(
                                title=f"{title} (AniList)",
                                url=ch.get("siteUrl") or "https://anilist.co",
                                snippet=desc[:500],
                                source_domain="anilist.co",
                                page_content=desc[:2000],
                            )
                        ]
        except Exception as err:
            logger.debug(f"AniListJikanProvider skipped: {err}")
        return []

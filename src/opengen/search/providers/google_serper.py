"""
Google / Serper Search Engine Provider Adapter.
Provides high-accuracy organic search results and knowledge graphs via Google APIs.
"""
import os
import logging
import urllib.parse
from typing import List, Optional
import httpx

from opengen.search.models import SearchQuery, SearchResultItem
from opengen.search.providers.base import AbstractSearchProvider

logger = logging.getLogger(__name__)


class GoogleSearchProvider(AbstractSearchProvider):
    """Adapter for Google Search (via Serper Dev or Google Custom Search API)."""

    def __init__(
        self,
        serper_api_key: Optional[str] = None,
        google_api_key: Optional[str] = None,
        google_cse_id: Optional[str] = None
    ):
        self.serper_api_key = serper_api_key or os.environ.get("SERPER_API_KEY")
        self.google_api_key = google_api_key or os.environ.get("GOOGLE_SEARCH_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.google_cse_id = google_cse_id or os.environ.get("GOOGLE_CSE_ID")

    def is_available(self) -> bool:
        return bool(self.serper_api_key or (self.google_api_key and self.google_cse_id))

    def search(self, request: SearchQuery) -> List[SearchResultItem]:
        if self.serper_api_key:
            return self._search_serper(request)
        elif self.google_api_key and self.google_cse_id:
            return self._search_google_cse(request)
        return []

    def _search_serper(self, request: SearchQuery) -> List[SearchResultItem]:
        query = request.query.strip()
        if request.target_site:
            query = f"site:{request.target_site} {query}"

        url = "https://google.serper.dev/search"
        headers = {
            "X-API-KEY": self.serper_api_key,
            "Content-Type": "application/json"
        }
        payload = {"q": query, "num": request.num_results}

        items: List[SearchResultItem] = []
        try:
            logger.info(f"Querying Google Serper: '{query}'")
            with httpx.Client(timeout=10.0) as client:
                res = client.post(url, json=payload, headers=headers)
                if res.status_code == 200:
                    data = res.json()
                    for org in data.get("organic", [])[:request.num_results]:
                        link = org.get("link", "")
                        domain = urllib.parse.urlparse(link).netloc
                        items.append(SearchResultItem(
                            title=org.get("title", ""),
                            url=link,
                            snippet=org.get("snippet", ""),
                            source_domain=domain,
                            published_date=org.get("date")
                        ))
        except Exception as e:
            logger.warning(f"Google Serper search error: {e}")

        return items

    def _search_google_cse(self, request: SearchQuery) -> List[SearchResultItem]:
        query = request.query.strip()
        if request.target_site:
            query = f"site:{request.target_site} {query}"

        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": self.google_api_key,
            "cx": self.google_cse_id,
            "q": query,
            "num": min(10, request.num_results)
        }

        items: List[SearchResultItem] = []
        try:
            logger.info(f"Querying Google Custom Search: '{query}'")
            with httpx.Client(timeout=10.0) as client:
                res = client.get(url, params=params)
                if res.status_code == 200:
                    data = res.json()
                    for item in data.get("items", [])[:request.num_results]:
                        link = item.get("link", "")
                        domain = urllib.parse.urlparse(link).netloc
                        items.append(SearchResultItem(
                            title=item.get("title", ""),
                            url=link,
                            snippet=item.get("snippet", ""),
                            source_domain=domain
                        ))
        except Exception as e:
            logger.warning(f"Google CSE search error: {e}")

        return items

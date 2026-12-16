"""
DuckDuckGo Zero-Cost Search Provider Adapter.
Provides free, keyless internet search capabilities with automated fallback.
"""
import logging
import urllib.parse
from typing import List
import httpx
from bs4 import BeautifulSoup

from opengen.search.models import SearchQuery, SearchResultItem
from opengen.search.providers.base import AbstractSearchProvider
from opengen.search.scraper import USER_AGENT

logger = logging.getLogger(__name__)


class DuckDuckGoSearchProvider(AbstractSearchProvider):
    """Zero-key free search adapter querying DuckDuckGo HTML endpoint."""

    SEARCH_URL = "https://html.duckduckgo.com/html/"

    def is_available(self) -> bool:
        return True  # Always available without mandatory API keys

    def search(self, request: SearchQuery) -> List[SearchResultItem]:
        query = request.query.strip()
        if request.target_site:
            query = f"site:{request.target_site} {query}"

        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }
        data = {"q": query}

        items: List[SearchResultItem] = []
        try:
            logger.info(f"Querying DuckDuckGo: '{query}' (limit={request.num_results})")
            with httpx.Client(timeout=10.0, follow_redirects=True, headers=headers) as client:
                res = client.post(self.SEARCH_URL, data=data)
                if res.status_code == 200:
                    items = self._parse_ddg_html(res.text, max_results=request.num_results)
                else:
                    logger.warning(f"DuckDuckGo returned status HTTP {res.status_code}")
        except Exception as e:
            logger.warning(f"DuckDuckGo search error: {e}")

        return items

    @classmethod
    def _parse_ddg_html(cls, html: str, max_results: int = 5) -> List[SearchResultItem]:
        soup = BeautifulSoup(html, "html.parser")
        results: List[SearchResultItem] = []

        for result_div in soup.find_all("div", class_="result")[:max_results]:
            title_tag = result_div.find("a", class_="result__a")
            snippet_tag = result_div.find("a", class_="result__snippet")

            if not title_tag:
                continue

            raw_href = title_tag.get("href", "")
            title = title_tag.get_text(strip=True)
            snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

            # Resolve actual URL from DuckDuckGo redirect link
            clean_url = raw_href
            if "uddg=" in raw_href:
                try:
                    parsed = urllib.parse.urlparse(raw_href)
                    qs = urllib.parse.parse_qs(parsed.query)
                    if "uddg" in qs:
                        clean_url = qs["uddg"][0]
                except Exception:
                    pass

            domain = urllib.parse.urlparse(clean_url).netloc

            if clean_url and title:
                results.append(SearchResultItem(
                    title=title,
                    url=clean_url,
                    snippet=snippet,
                    source_domain=domain
                ))

        return results

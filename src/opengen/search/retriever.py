"""
Unified Live Web Retriever & Grounding Intelligence Hub.
Coordinates tiered search providers, deep page scraping, L2 disk caching,
and engine-specific factual/visual synthesis.
"""
import logging
import re
from typing import List, Optional, Tuple, Dict, Any

from opengen.search.models import SearchQuery, SearchResultItem, WebGroundingReport
from opengen.search.cache import SearchCache
from opengen.search.scraper import WebPageScraper
from opengen.search.providers.duckduckgo import DuckDuckGoSearchProvider
from opengen.search.providers.entity_apis import AniListJikanProvider, WikipediaRestProvider
from opengen.search.providers.google_serper import GoogleSearchProvider

logger = logging.getLogger(__name__)


class LiveWebRetriever:
    """Master entrypoint for OpenGen Web Grounding & Live Internet Intelligence."""

    def __init__(self):
        self.google_provider = GoogleSearchProvider()
        self.ddg_provider = DuckDuckGoSearchProvider()
        self.wiki_provider = WikipediaRestProvider()
        self.anilist_provider = AniListJikanProvider()

    def search(
        self,
        query: str,
        num_results: int = 5,
        search_type: str = "general",
        target_site: Optional[str] = None,
        bypass_cache: bool = False
    ) -> List[SearchResultItem]:
        """
        Executes web search with L2 caching and multi-tier provider fallback.
        Priority:
          1. L2 Persistent Disk Cache (0 credits, <1ms)
          2. Google / Serper (if API key available)
          3. DuckDuckGo (Free, zero-key fallback)
        """
        req = SearchQuery(
            query=query,
            num_results=num_results,
            search_type=search_type,
            target_site=target_site,
            bypass_cache=bypass_cache
        )

        query_hash = SearchCache.compute_hash(req.query, req.search_type, req.target_site)

        # 1. Check L2 Disk Cache
        if not bypass_cache:
            cached_results = SearchCache.get(query_hash)
            if cached_results is not None:
                return cached_results[:num_results]

        # 2. Query Available Providers
        results: List[SearchResultItem] = []
        if self.google_provider.is_available():
            try:
                results = self.google_provider.search(req)
            except Exception as e:
                logger.warning(f"Google provider failed: {e}. Falling back to DuckDuckGo...")

        if not results:
            if search_type in {"character", "image", "visual"} or any(w in req.query.lower() for w in ("anime", "manga", "character")):
                results = self.anilist_provider.search(req)
            if not results:
                results = self.ddg_provider.search(req)
            if not results:
                results = self.wiki_provider.search(req)
            elif search_type in {"document", "presentation", "spreadsheet", "general"}:
                results.extend(self.wiki_provider.search(req)[:2])

        # 3. Store into L2 Persistent Cache
        if results:
            SearchCache.set(query_hash, results)

        return results[:num_results]

    def scrape_url(self, url: str, max_chars: int = 4000) -> Tuple[str, List[Dict[str, Any]]]:
        """Scrapes web page returning clean readable text and tabular records."""
        return WebPageScraper.scrape_url(url, max_chars=max_chars)

    def ground_topic(
        self,
        topic: str,
        engine_target: str = "general",
        num_results: int = 4,
        scrape_top: int = 2
    ) -> WebGroundingReport:
        """
        Conducts autonomous multi-step web research on a topic, extracts structured facts,
        and packages a WebGroundingReport tailored for OpenGen Engines A, B, C, D, or E.
        """
        logger.info(f"Grounding topic '{topic}' for engine '{engine_target}'...")

        queries = [topic.strip()]
        if engine_target in ["character", "image", "visual"]:
            queries = [
                f"{topic} character appearance design wiki",
                f"{topic} visual aesthetics concept art"
            ]
        elif engine_target in ["presentation", "document", "finance"]:
            queries = [
                f"{topic} statistics market data report",
                f"{topic} facts overview"
            ]

        all_results: List[SearchResultItem] = []
        seen_urls = set()

        for q in queries[:2]:
            res = self.search(query=q, num_results=num_results, search_type=engine_target)
            for r in res:
                if r.url not in seen_urls:
                    seen_urls.add(r.url)
                    all_results.append(r)

        # Deep scrape top pages
        extracted_tables = []
        page_chunks = []
        for item in all_results[:scrape_top]:
            content, tables = self.scrape_url(item.url, max_chars=2500)
            if content:
                item.page_content = content
                page_chunks.append(f"Source [{item.source_domain}]:\n{content}")
            if tables:
                item.tables = tables
                extracted_tables.extend(tables)

        # Formulate factual digest
        factual_digest = "\n\n".join(page_chunks)
        if not factual_digest and all_results:
            factual_digest = "\n\n".join([f"- {r.title}: {r.snippet}" for r in all_results])

        # Extract visual tags if targeting visual engines (Engine C)
        visual_tags: List[str] = []
        if engine_target in ["character", "image", "visual"] or "character" in topic.lower() or "anime" in topic.lower():
            visual_tags = self._extract_visual_tags(factual_digest, topic)

        # Extract metrics
        extracted_metrics = self._extract_quantitative_metrics(factual_digest)

        return WebGroundingReport(
            original_topic=topic,
            queries_executed=queries,
            citations=all_results,
            factual_digest=factual_digest,
            extracted_metrics=extracted_metrics,
            visual_tags=visual_tags,
            cost_usd=0.0
        )

    @classmethod
    def _extract_visual_tags(cls, text: str, topic: str) -> List[str]:
        """Extracts canonical appearance attributes (hair, eyes, clothes, setting, mood)."""
        if not text.strip():
            return []
        try:
            from opengen.hardware.capabilities import CapabilityMatrix
            if CapabilityMatrix.snapshot().get("ollama_online"):
                from pydantic import BaseModel
                from opengen.providers.manager import provider_manager

                class _VisualTagsOut(BaseModel):
                    tags: List[str]

                res, _ = provider_manager.generate_structured(
                    prompt=f"Extract <=8 crisp physical appearance tags (hair, eyes, outfit, setting) for '{topic}' from:\n{text[:1200]}",
                    response_model=_VisualTagsOut,
                    task_complexity="trivial_local",
                )
                clean = [str(t).strip() for t in res.tags if str(t).strip()]
                if clean:
                    return clean[:10]
        except Exception:
            pass

        tags: List[str] = []
        text_lower = text.lower()

        hair_match = re.findall(
            r"(spiky\s+\w+|short\s+\w+|long\s+\w+|black|dark\s+brown|brown|blonde|silver|white|red|blue|green|purple|pink|chestnut)\s+hair",
            text_lower,
        )
        for h in dict.fromkeys(hair_match):
            tags.append(f"{h} hair")

        eye_match = re.findall(
            r"(amber|khaki|brown|blue|green|red|violet|purple|gold|hazel|golden)\s+eyes",
            text_lower,
        )
        for e in dict.fromkeys(eye_match):
            tags.append(f"{e} eyes")

        for garment in (
            "school uniform", "crimson blazer", "red blazer", "dark blue blazer", "gold trim",
            "suit", "blazer", "hoodie", "kimono", "armor", "jacket", "coat",
            "tie", "necktie", "slacks", "glasses", "classroom", "anime",
        ):
            if garment in text_lower:
                tags.append(garment)

        for mood in ("calm expression", "stoic", "smiling", "intense", "cheerful", "mysterious", "blank expression"):
            if mood in text_lower:
                tags.append(mood)

        return list(dict.fromkeys(tags))[:12]

    @classmethod
    def _extract_quantitative_metrics(cls, text: str) -> Dict[str, Any]:
        """Extracts key quantitative metrics (percentages, currencies, counts)."""
        metrics: Dict[str, Any] = {}
        # Find percentages: e.g. "82.4%"
        pcts = re.findall(r"(\b[A-Za-z\s]{3,20}):?\s*(\d+(?:\.\d+)?%)", text)
        for label, val in pcts[:5]:
            lbl = label.strip()
            if len(lbl) > 2 and lbl not in metrics:
                metrics[lbl] = val

        # Find currencies: e.g. "$45 billion" or "$49/mo"
        curr = re.findall(r"(\$[0-9]+(?:\.[0-9]+)?\s*(?:billion|million|trillion|k|/mo)?)", text)
        if curr:
            metrics["financial_datapoints"] = curr[:4]

        return metrics


live_web_retriever = LiveWebRetriever()

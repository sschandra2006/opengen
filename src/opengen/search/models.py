"""
Domain models for OpenGen Autonomous Web Grounding & Live Search.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class SearchQuery(BaseModel):
    query: str
    num_results: int = Field(default=5, ge=1, le=20)
    search_type: str = Field(default="general", description="general, news, character, finance")
    target_site: Optional[str] = None
    bypass_cache: bool = False


class SearchResultItem(BaseModel):
    title: str
    url: str
    snippet: str
    source_domain: str = ""
    published_date: Optional[str] = None
    page_content: Optional[str] = None  # Scraped and cleaned markdown
    tables: List[Dict[str, Any]] = Field(default_factory=list)


class WebGroundingReport(BaseModel):
    original_topic: str
    queries_executed: List[str] = Field(default_factory=list)
    citations: List[SearchResultItem] = Field(default_factory=list)
    factual_digest: str = ""
    extracted_metrics: Dict[str, Any] = Field(default_factory=dict)
    visual_tags: List[str] = Field(default_factory=list)
    cost_usd: float = 0.0

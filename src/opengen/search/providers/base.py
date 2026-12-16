"""
Abstract Base Provider for OpenGen Search Engines.
"""
from abc import ABC, abstractmethod
from typing import List
from opengen.search.models import SearchQuery, SearchResultItem


class AbstractSearchProvider(ABC):
    """Abstract interface that every search engine adapter must implement."""

    @abstractmethod
    def search(self, request: SearchQuery) -> List[SearchResultItem]:
        """Executes search query and returns ranked search results."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Determines if the provider is configured and available for execution."""
        pass

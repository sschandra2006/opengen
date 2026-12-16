"""
Deep Web Content Scraper & Table Ingestion Engine.
Fetches web pages, sanitizes layout noise, and extracts tabular data into structured dicts.
"""
import logging
import re
from typing import Tuple, List, Dict, Any, Optional
import httpx

logger = logging.getLogger(__name__)

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"


class WebPageScraper:
    """Scrapes, extracts, and normalizes unstructured web text and tables."""

    @classmethod
    def scrape_url(cls, url: str, max_chars: int = 4000, timeout_seconds: float = 12.0) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Fetches web page and extracts clean content text plus any structured HTML tables.
        Returns (clean_markdown_text, extracted_tables).
        """
        headers = {"User-Agent": USER_AGENT}
        try:
            with httpx.Client(timeout=timeout_seconds, follow_redirects=True, headers=headers) as client:
                res = client.get(url)
                if res.status_code != 200:
                    logger.warning(f"Failed to fetch {url}: HTTP {res.status_code}")
                    return "", []

                return cls.parse_html(res.text, max_chars=max_chars)
        except Exception as e:
            logger.warning(f"Error scraping {url}: {e}")
            return "", []

    @classmethod
    def parse_html(cls, html_content: str, max_chars: int = 4000) -> Tuple[str, List[Dict[str, Any]]]:
        """Parses raw HTML string into clean readable text and tabular records."""
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            clean = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", html_content, flags=re.I | re.S)
            clean = re.sub(r"<[^>]+>", "\n", clean)
            lines = [line.strip() for line in clean.splitlines() if line.strip()]
            out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
            return (out[:max_chars] + "\n...[truncated]") if len(out) > max_chars else out, []

        soup = BeautifulSoup(html_content, "html.parser")

        # 1. Strip script, style, nav, footer, header tags
        for element in soup(["script", "style", "nav", "footer", "header", "noscript", "aside", "svg"]):
            element.decompose()

        # 2. Extract HTML tables
        extracted_tables: List[Dict[str, Any]] = []
        for table_idx, table in enumerate(soup.find_all("table")[:3]):  # Limit to top 3 tables
            rows = []
            headers = [th.get_text(strip=True) for th in table.find_all("th")]
            for tr in table.find_all("tr"):
                cells = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]
                if cells:
                    rows.append(cells)

            if rows:
                extracted_tables.append({
                    "table_index": table_idx + 1,
                    "headers": headers if headers else rows[0],
                    "rows": rows[1:] if headers else rows
                })

        # 3. Extract text content
        text = soup.get_text(separator="\n")
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        cleaned_text = "\n".join(lines)

        # Collapse excessive whitespace
        cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text)
        if len(cleaned_text) > max_chars:
            cleaned_text = cleaned_text[:max_chars] + "\n...[truncated]"

        return cleaned_text, extracted_tables

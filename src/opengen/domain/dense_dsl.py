"""
OpenGen Universal Dense Semantic DSL Parser.
Parses pipe-, tab-, or semicolon-delimited streams into typed Pydantic models
on pure CPU (<0.5ms, 0 AI tokens) for 60%-80% output token reduction.
"""
from __future__ import annotations

import re
import time
from typing import Any, Dict, List, Optional, Tuple
from pydantic import BaseModel, Field


class CatalogItem(BaseModel):
    sku: str = Field(..., description="Unique SKU code or identifier")
    name: str = Field(..., description="Product name")
    category: str = Field(..., description="Category classification")
    mrp: float = Field(..., description="Maximum Retail Price / Standard Price")
    discounted_price: float = Field(..., description="Effective / Discounted Price")
    unit: Optional[str] = Field(None, description="Packaging unit (e.g. 500ml, 1kg, pkt)")
    is_hero: bool = Field(False, description="Whether item qualifies as a hero spotlight product")


class BentoMetricItem(BaseModel):
    label: str = Field(..., description="Metric label")
    value: str = Field(..., description="Metric value")
    trend: Optional[str] = Field(None, description="Trend indicator (e.g. +14%, stable)")
    unit: Optional[str] = Field(None, description="Unit or suffix")


class DenseParseResult(BaseModel):
    items: List[CatalogItem] = Field(default_factory=list)
    total_parsed: int = 0
    malformed_lines: List[Tuple[int, str, str]] = Field(default_factory=list)
    parse_time_ms: float = 0.0


def _clean_numeric(value_str: str) -> float:
    cleaned = re.sub(r"[^\d.-]", "", value_str.strip())
    return float(cleaned) if cleaned else 0.0


def _strip_outer_markdown(text: str) -> str:
    cleaned = text.strip()
    if "```" in cleaned:
        match = re.search(r"```(?:\w+)?\s*([\s\S]*?)\s*```", cleaned)
        if match:
            cleaned = match.group(1).strip()
    return cleaned


def _parse_catalog_line(line_idx: int, raw_line: str, delimiter: str) -> Tuple[Optional[CatalogItem], Optional[Tuple[int, str, str]]]:
    line = raw_line.strip()
    if delimiter in line:
        parts = [p.strip() for p in line.split(delimiter)]
    elif "\t" in line and delimiter != "\t":
        parts = [p.strip() for p in line.split("\t")]
    else:
        return None, (line_idx, raw_line, f"Delimiter '{delimiter}' not found in line")

    if len(parts) < 5:
        return None, (line_idx, raw_line, f"Expected at least 5 delimited fields, found {len(parts)}")

    try:
        is_hero = len(parts) > 6 and parts[6].lower() in {"true", "1", "yes", "hero"}
        item = CatalogItem(
            sku=parts[0],
            name=parts[1],
            category=parts[2],
            mrp=_clean_numeric(parts[3]),
            discounted_price=_clean_numeric(parts[4]),
            unit=parts[5] if len(parts) > 5 and parts[5] else None,
            is_hero=is_hero,
        )
        return item, None
    except Exception as exc:
        return None, (line_idx, raw_line, f"Field conversion error: {exc}")


def parse_dense_items_with_telemetry(raw_output: str, delimiter: str = "|") -> DenseParseResult:
    t0 = time.perf_counter()
    items: List[CatalogItem] = []
    malformed: List[Tuple[int, str, str]] = []
    for line_idx, raw_line in enumerate(_strip_outer_markdown(raw_output).splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        item, err = _parse_catalog_line(line_idx, raw_line, delimiter)
        if item is not None:
            items.append(item)
        elif err is not None:
            malformed.append(err)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 3)
    return DenseParseResult(items=items, total_parsed=len(items), malformed_lines=malformed, parse_time_ms=elapsed_ms)


def parse_dense_items(raw_output: str, delimiter: str = "|") -> List[CatalogItem]:
    return parse_dense_items_with_telemetry(raw_output, delimiter=delimiter).items


def parse_dense_metrics(raw_output: str, delimiter: str = "|") -> List[BentoMetricItem]:
    metrics: List[BentoMetricItem] = []
    for raw_line in _strip_outer_markdown(raw_output).splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or delimiter not in line:
            continue
        parts = [p.strip() for p in line.split(delimiter)]
        if len(parts) >= 2:
            metrics.append(BentoMetricItem(
                label=parts[0],
                value=parts[1],
                trend=parts[2] if len(parts) > 2 and parts[2] else None,
                unit=parts[3] if len(parts) > 3 and parts[3] else None,
            ))
    return metrics


def parse_dense_kv_blocks(raw_output: str, delimiter: str = "|") -> List[List[str]]:
    """Generic zero-token dense parser for multi-engine IR rows (slides, scenes, hooks)."""
    rows: List[List[str]] = []
    for raw_line in _strip_outer_markdown(raw_output).splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or delimiter not in line:
            continue
        rows.append([p.strip() for p in line.split(delimiter)])
    return rows


def serialize_dense_items(items: List[CatalogItem], delimiter: str = "|") -> str:
    return "\n".join(
        f"{it.sku}{delimiter}{it.name}{delimiter}{it.category}{delimiter}{it.mrp}"
        f"{delimiter}{it.discounted_price}{delimiter}{it.unit or ''}{delimiter}{'true' if it.is_hero else 'false'}"
        for it in items
    )


def calculate_token_savings(items: List[CatalogItem]) -> Dict[str, Any]:
    count = len(items)
    json_est = count * 32
    dense_est = count * 8
    saved = max(0, json_est - dense_est)
    return {
        "item_count": count,
        "json_estimated_tokens": json_est,
        "dense_estimated_tokens": dense_est,
        "tokens_saved": saved,
        "reduction_percentage": round((saved / max(1, json_est)) * 100, 1),
    }


def encode_toon_table(rows: List[Dict[str, Any]], table_name: str = "rows") -> str:
    """Encodes uniform dict rows as Token-Oriented Object Notation (for LLM inputs only)."""
    if not rows:
        return f"{table_name}[0]{{}}:"
    headers = list(rows[0].keys())
    header_line = f"{table_name}[{len(rows)}]{{{','.join(headers)}}}:"
    body = [
        "  " + ",".join(str(r.get(h, "")).replace("\n", " ").replace(",", ";") for h in headers)
        for r in rows
    ]
    return "\n".join([header_line] + body)


def decode_toon_table(toon_text: str) -> List[Dict[str, str]]:
    """Losslessly decodes a TOON table header + rows back into a list of dicts."""
    lines = [ln for ln in toon_text.splitlines() if ln.strip()]
    if not lines:
        return []
    match = re.match(r"^\s*[^\[\s]+\[\d+\]\{([^}]*)\}:\s*$", lines[0])
    if not match:
        raise ValueError(f"Invalid TOON header: {lines[0]!r}")
    headers = [h.strip() for h in match.group(1).split(",") if h.strip()]
    if not headers:
        return []
    out: List[Dict[str, str]] = []
    for ln in lines[1:]:
        vals = [v.strip() for v in ln.split(",")]
        out.append({h: (vals[i] if i < len(vals) else "") for i, h in enumerate(headers)})
    return out


def parse_motion_l1_dsl(raw_dsl: str) -> List[Dict[str, Any]]:
    """Expands compact 4-field L1 Motion Line-DSL into L2 scene dicts with zero LLM tokens."""
    scenes: List[Dict[str, Any]] = []
    for raw_line in _strip_outer_markdown(raw_dsl).splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "|" not in line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3:
            continue
        role, span, text = parts[0].lower(), parts[1], parts[2]
        motion = parts[3].lower() if len(parts) > 3 and parts[3] else "fade"
        span_match = re.match(r"^(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)$", span)
        if not span_match:
            continue
        start, end = float(span_match.group(1)), float(span_match.group(2))
        if end <= start:
            continue
        scenes.append({
            "role": role,
            "start": start,
            "end": end,
            "duration": round(end - start, 3),
            "text": text,
            "motion": motion,
        })
    return scenes

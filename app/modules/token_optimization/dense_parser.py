"""Compatibility shim: canonical Dense DSL lives in opengen.domain.dense_dsl."""
from opengen.domain.dense_dsl import (
    BentoMetricItem,
    CatalogItem,
    DenseParseResult,
    calculate_token_savings,
    parse_dense_items,
    parse_dense_items_with_telemetry,
    parse_dense_kv_blocks,
    parse_dense_metrics,
    serialize_dense_items,
)

__all__ = [
    "CatalogItem",
    "BentoMetricItem",
    "DenseParseResult",
    "parse_dense_items",
    "parse_dense_items_with_telemetry",
    "parse_dense_metrics",
    "parse_dense_kv_blocks",
    "serialize_dense_items",
    "calculate_token_savings",
]

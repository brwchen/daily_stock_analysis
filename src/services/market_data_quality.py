"""Deterministic quality checks for market-index snapshots.

The market-review LLM must not be the first component to discover that a
provider returned inconsistent price fields.  This module keeps the checks
small and provider-agnostic so they can be applied before data enters the
reporting layer.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Tuple


def _finite_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def normalize_market_index_item(
    item: Mapping[str, Any],
    *,
    pct_tolerance: float = 0.05,
    amount_tolerance: float = 0.01,
) -> Tuple[Dict[str, Any], List[str]]:
    """Normalize derived index fields and return deterministic quality warnings.

    ``change`` and ``change_pct`` are derived from ``current`` and
    ``prev_close`` whenever both are valid.  Provider-supplied derived values
    are still checked and any disagreement is surfaced in
    ``data_quality_warnings`` instead of being silently trusted.

    The returned mapping is a copy; callers do not mutate a provider payload.
    """

    normalized = dict(item)
    warnings: List[str] = []

    current = _finite_float(normalized.get("current"))
    prev_close = _finite_float(normalized.get("prev_close"))
    if current is not None and current > 0 and prev_close is not None and prev_close > 0:
        derived_change = current - prev_close
        derived_pct = derived_change / prev_close * 100.0

        supplied_change = _finite_float(normalized.get("change"))
        if supplied_change is not None and not math.isclose(
            supplied_change,
            derived_change,
            abs_tol=amount_tolerance,
            rel_tol=1e-6,
        ):
            warnings.append("change_inconsistent_with_current_and_prev_close")

        supplied_pct = _finite_float(normalized.get("change_pct"))
        if supplied_pct is not None and not math.isclose(
            supplied_pct,
            derived_pct,
            abs_tol=pct_tolerance,
            rel_tol=1e-6,
        ):
            warnings.append("change_pct_inconsistent_with_current_and_prev_close")

        # The price pair is the source of truth for derived fields.  Rounding
        # here also keeps all index providers on the same display precision.
        normalized["change"] = round(derived_change, 4)
        normalized["change_pct"] = round(derived_pct, 2)

    open_price = _finite_float(normalized.get("open"))
    high = _finite_float(normalized.get("high"))
    low = _finite_float(normalized.get("low"))
    for field_name, value in (("open", open_price), ("high", high), ("low", low)):
        if value is not None and value <= 0:
            warnings.append(f"{field_name}_must_be_positive")

    positive_prices = [value for value in (open_price, high, low, current) if value is not None and value > 0]
    if positive_prices and high is not None and high < max(positive_prices):
        warnings.append("high_below_observed_price")
    if positive_prices and low is not None and low > min(positive_prices):
        warnings.append("low_above_observed_price")

    if warnings:
        normalized["data_quality"] = "partial"
        normalized["data_quality_warnings"] = list(dict.fromkeys(warnings))

    return normalized, list(dict.fromkeys(warnings))

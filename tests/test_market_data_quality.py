from src.services.market_data_quality import normalize_market_index_item


def test_recomputes_change_pct_and_surfaces_provider_conflict() -> None:
    normalized, warnings = normalize_market_index_item(
        {
            "code": "VIX",
            "current": 17.69,
            "prev_close": 16.82,
            "change": 0.87,
            "change_pct": 0.0,
            "open": 17.62,
            "high": 19.47,
            "low": 17.36,
        }
    )

    assert normalized["change"] == 0.87
    assert normalized["change_pct"] == 5.17
    assert "change_pct_inconsistent_with_current_and_prev_close" in warnings
    assert normalized["data_quality"] == "partial"


def test_keeps_consistent_provider_values_clean() -> None:
    normalized, warnings = normalize_market_index_item(
        {
            "code": "SPX",
            "current": 5100.0,
            "prev_close": 5000.0,
            "change": 100.0,
            "change_pct": 2.0,
            "open": 5050.0,
            "high": 5120.0,
            "low": 5040.0,
        }
    )

    assert normalized["change_pct"] == 2.0
    assert warnings == []
    assert "data_quality" not in normalized


def test_detects_invalid_ohlc_bounds() -> None:
    normalized, warnings = normalize_market_index_item(
        {
            "code": "TEST",
            "current": 100.0,
            "prev_close": 95.0,
            "change": 5.0,
            "change_pct": 5.26,
            "open": 99.0,
            "high": 98.0,
            "low": 101.0,
        }
    )

    assert "high_below_observed_price" in warnings
    assert "low_above_observed_price" in warnings
    assert normalized["data_quality"] == "partial"

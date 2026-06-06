"""Fetch EU ETF fundamentals via justetf-scraping (requires ISIN)."""

from __future__ import annotations


def get_etf_fundamentals(isin: str) -> dict:
    """Fetch metadata, holdings, and live quote for a UCITS ETF from justETF.

    Args:
        isin: ISIN string (e.g. "IE00BK5BQT80"). Must be a UCITS ETF.

    Returns dict with ETF metadata, holdings, country/sector breakdown, and live price.
    Returns {"error": ...} on failure.
    """
    if not isin:
        return {"error": "ISIN is required for ETF fundamentals lookup."}

    try:
        import justetf_scraping  # type: ignore
    except ImportError:
        return {
            "error": (
                "justetf-scraping not installed. "
                "Run: .venv/bin/pip install git+https://github.com/druzsan/justetf-scraping.git"
            )
        }

    try:
        overview = justetf_scraping.get_etf_overview(isin)
    except Exception as e:
        return {"error": f"Failed to fetch ETF overview for ISIN {isin}: {e}"}

    result: dict = {
        "isin": overview.get("isin", isin),
        "name": overview.get("name", ""),
        "description": overview.get("description", ""),
        "index_tracked": overview.get("index", ""),
        "investment_focus": overview.get("investment_focus", ""),
        "ter_pct": overview.get("ter"),
        "fund_size_meur": overview.get("fund_size_eur"),
        "inception_date": overview.get("inception_date", ""),
        "fund_domicile": overview.get("fund_domicile", ""),
        "fund_currency": overview.get("fund_currency", ""),
        "fund_provider": overview.get("fund_provider", ""),
        "replication": overview.get("replication", ""),
        "distribution_policy": overview.get("distribution_policy", ""),
        "distribution_frequency": overview.get("distribution_frequency", ""),
        "currency_hedged": overview.get("currency_hedged", False),
        "sustainability": overview.get("sustainability", False),
        "volatility_1y_pct": overview.get("volatility_1y"),
        "top_holdings": overview.get("top_holdings", []),
        "country_allocation": overview.get("countries", []),
        "sector_allocation": overview.get("sectors", []),
        "holdings_date": overview.get("holdings_date", ""),
    }

    # Live Gettex quote
    gettex = overview.get("gettex")
    if gettex is not None:
        try:
            result["live_quote"] = {
                "exchange": "Gettex",
                "last": gettex.last,
                "bid": gettex.bid,
                "ask": gettex.ask,
                "mid": gettex.mid,
                "spread_pct": gettex.spread_percentage,
                "day_change_pct": gettex.day_to_day_percentage,
                "timestamp": str(gettex.timestamp),
            }
        except Exception:
            pass

    # Price history summary from load_chart
    try:
        chart = justetf_scraping.load_chart(isin)
        if chart is not None and not chart.empty:
            prices = chart["quote"]
            result["chart_history"] = {
                "start_date": str(prices.index[0].date()),
                "end_date": str(prices.index[-1].date()),
                "start_price": round(float(prices.iloc[0]), 4),
                "current_price": round(float(prices.iloc[-1]), 4),
                "all_time_high": round(float(prices.max()), 4),
                "total_return_inception_pct": float(round(
                    (prices.iloc[-1] / prices.iloc[0] - 1) * 100, 2
                )),
            }
            # Include dividend data if available
            if "cumulative_dividends" in chart.columns:
                result["chart_history"]["cumulative_dividends"] = round(
                    float(chart["cumulative_dividends"].iloc[-1]), 4
                )
    except Exception as e:
        result["chart_note"] = f"Price chart unavailable: {e}"

    return result

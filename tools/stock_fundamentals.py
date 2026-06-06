"""Fetch stock and US ETF fundamentals via yfinance."""

from __future__ import annotations

import yfinance as yf
import pandas as pd
from datetime import date, timedelta


_WANTED_INFO_FIELDS = [
    "longName", "shortName", "sector", "industry", "country", "currency",
    "quoteType", "marketCap", "enterpriseValue",
    "trailingPE", "forwardPE", "priceToSalesTrailing12Months", "priceToBook",
    "trailingEps", "forwardEps", "earningsGrowth", "revenueGrowth",
    "totalRevenue", "grossMargins", "operatingMargins", "profitMargins",
    "beta", "fiftyTwoWeekHigh", "fiftyTwoWeekLow", "regularMarketPrice",
    "dividendYield", "dividendRate", "payoutRatio", "exDividendDate",
    "totalCash", "totalDebt", "debtToEquity", "returnOnEquity", "returnOnAssets",
    "freeCashflow", "operatingCashflow",
    # ETF-specific
    "yield", "totalAssets", "ytdReturn",
    "threeYearAverageReturn", "fiveYearAverageReturn", "beta3Year",
    "category", "fundFamily", "fundInceptionDate",
]


def get_stock_fundamentals(ticker: str) -> dict:
    """Return valuation, growth, and analyst data for a stock or US ETF.

    Returns dict or {"error": ...}.
    """
    ticker = ticker.upper().strip()
    t = yf.Ticker(ticker)

    try:
        info = t.info
    except Exception as e:
        return {"error": f"yfinance info fetch failed for {ticker}: {e}"}

    if not info or info.get("quoteType") is None:
        return {"error": f"No data returned by yfinance for {ticker}. Check ticker."}

    result: dict = {"ticker": ticker}

    for field in _WANTED_INFO_FIELDS:
        val = info.get(field)
        if val is not None:
            result[field] = val

    # Analyst recommendations (last 6 months)
    try:
        recs = t.recommendations
        if recs is not None and not recs.empty:
            cutoff = pd.Timestamp.now() - pd.DateOffset(months=6)
            recent = recs[recs.index >= cutoff] if recs.index.tz is None else recs[recs.index >= cutoff.tz_localize(recs.index.tz)]
            if not recent.empty:
                result["analyst_recommendations_6m"] = recent.tail(10).to_dict(orient="records")
    except Exception:
        pass

    # Analyst price targets
    try:
        targets = t.analyst_price_targets
        if targets is not None:
            result["analyst_price_targets"] = targets if isinstance(targets, dict) else targets.to_dict()
    except Exception:
        pass

    # Institutional holders
    try:
        inst = t.institutional_holders
        if inst is not None and not inst.empty:
            result["top_institutional_holders"] = inst.head(10).to_dict(orient="records")
    except Exception:
        pass

    # Dividend history (last 3 years)
    try:
        divs = t.dividends
        cutoff = date.today() - timedelta(days=3 * 365)
        recent_divs = divs[divs.index.date >= cutoff] if not divs.empty else divs
        if not recent_divs.empty:
            result["dividend_history_3y"] = {
                str(k.date()): round(float(v), 4)
                for k, v in recent_divs.items()
            }
            result["total_dividends_3y"] = round(float(recent_divs.sum()), 4)
    except Exception:
        pass

    return result

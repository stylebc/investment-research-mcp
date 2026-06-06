"""Resolve a ticker symbol to an unambiguous ISIN.

Resolution chain:
1. KNOWN_ISINS hardcoded map (portfolio ETFs, instant)
2. yfinance .info["isin"]
3. justETF search API
"""

from __future__ import annotations

import re
import requests
import yfinance as yf

KNOWN_ISINS: dict[str, str] = {
    "VWCE.DE": "IE00BK5BQT80",
    "VAGF.DE": "IE00BG47KH54",
    "JGPI.DE": "IE0003UVYC20",
    "IHYG.L":  "IE00B66F4759",
    "IHYG.DE": "IE00B66F4759",
    "SPHY":    "US78468R6161",
}

EU_SUFFIXES = {".DE", ".L", ".MI", ".AS", ".PA", ".SW", ".VI", ".BR", ".CO", ".ST", ".HE", ".OL", ".LS"}

JUSTETF_SEARCH_URL = "https://www.justetf.com/api/etfs"


def _is_eu_ticker(ticker: str) -> bool:
    suffix = "." + ticker.rsplit(".", 1)[-1] if "." in ticker else ""
    return suffix.upper() in EU_SUFFIXES


def _justetf_lookup(ticker: str) -> dict | None:
    """Query justETF search API for ticker; return first match or None."""
    base = ticker.split(".")[0]
    try:
        resp = requests.get(
            JUSTETF_SEARCH_URL,
            params={"search": base, "country": "DE", "currency": "EUR"},
            headers={"Accept": "application/json"},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        etfs = data.get("etfs", data) if isinstance(data, dict) else data
        if not etfs:
            return None
        hit = etfs[0]
        isin = hit.get("isin") or hit.get("ISIN")
        name = hit.get("name") or hit.get("longName") or hit.get("shortName", "")
        return {"isin": isin, "name": name} if isin else None
    except Exception:
        return None


def resolve_isin(ticker: str) -> dict:
    """Resolve ticker to ISIN and asset metadata.

    Returns:
        {
            "ticker": str,
            "isin": str | None,
            "name": str,
            "asset_type": "eu_etf" | "us_etf" | "stock",
            "is_eu_listed": bool,
        }
    """
    ticker = ticker.upper().strip()
    is_eu = _is_eu_ticker(ticker)

    result: dict = {
        "ticker": ticker,
        "isin": None,
        "name": ticker,
        "asset_type": "eu_etf" if is_eu else "unknown",
        "is_eu_listed": is_eu,
    }

    # Step 1: known map
    if ticker in KNOWN_ISINS:
        result["isin"] = KNOWN_ISINS[ticker]

    # Step 2: yfinance .info
    if not result["isin"]:
        try:
            info = yf.Ticker(ticker).info
            result["isin"] = info.get("isin")
            result["name"] = info.get("longName") or info.get("shortName") or ticker
            quote_type = info.get("quoteType", "").upper()
            if not is_eu:
                result["asset_type"] = "us_etf" if quote_type == "ETF" else "stock"
        except Exception:
            pass
    else:
        try:
            info = yf.Ticker(ticker).info
            result["name"] = info.get("longName") or info.get("shortName") or ticker
            quote_type = info.get("quoteType", "").upper()
            if not is_eu:
                result["asset_type"] = "us_etf" if quote_type == "ETF" else "stock"
        except Exception:
            pass

    # Step 3: justETF API (EU tickers only)
    if not result["isin"] and is_eu:
        hit = _justetf_lookup(ticker)
        if hit:
            result["isin"] = hit["isin"]
            if hit["name"]:
                result["name"] = hit["name"]

    # Finalize asset_type for EU tickers
    if is_eu and result["asset_type"] == "unknown":
        result["asset_type"] = "eu_etf"

    return result

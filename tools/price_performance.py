"""Fetch price history via yfinance and compute performance metrics."""

from __future__ import annotations

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import date, timedelta


RISK_FREE_RATE = 0.025  # ECB deposit rate proxy


def _cagr(start: float, end: float, years: float) -> float | None:
    if years <= 0 or start <= 0:
        return None
    return (end / start) ** (1 / years) - 1


def _annualized_vol(returns: pd.Series) -> float:
    return float(returns.std() * np.sqrt(252))


def _sharpe(cagr: float | None, vol: float) -> float | None:
    if cagr is None or vol == 0:
        return None
    return (cagr - RISK_FREE_RATE) / vol


def _max_drawdown(prices: pd.Series) -> float:
    roll_max = prices.cummax()
    drawdown = (prices - roll_max) / roll_max
    return float(drawdown.min())


def _current_drawdown(prices: pd.Series) -> float:
    ath = prices.max()
    return float((prices.iloc[-1] - ath) / ath)


def _rsi(prices: pd.Series, period: int = 14) -> float:
    delta = prices.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return float(rsi.iloc[-1])


def _period_return(prices: pd.Series, days: int) -> float | None:
    if len(prices) < days:
        return None
    start = prices.iloc[-days]
    end = prices.iloc[-1]
    return float((end - start) / start)


def get_price_and_performance(ticker: str, period: str = "5y") -> dict:
    """Fetch OHLCV history and compute full performance metrics.

    Returns a dict suitable for JSON serialization.
    """
    ticker = ticker.upper().strip()
    hist = yf.Ticker(ticker).history(period=period, auto_adjust=True)

    if hist.empty:
        return {"error": f"No price data found for {ticker}"}

    close = hist["Close"].dropna()
    daily_returns = close.pct_change().dropna()

    current_price = float(close.iloc[-1])
    ath = float(close.max())
    trading_days = len(close)

    # Period returns (approximate trading-day counts)
    period_map = {"1M": 21, "3M": 63, "6M": 126, "1Y": 252, "3Y": 756, "5Y": 1260}
    period_returns: dict[str, float | None] = {}
    for label, days in period_map.items():
        period_returns[label] = _period_return(close, days)

    # CAGR
    cagr_3y = _cagr(close.iloc[-756], current_price, 3) if len(close) >= 756 else None
    cagr_5y = _cagr(close.iloc[-1260], current_price, 5) if len(close) >= 1260 else None

    vol = _annualized_vol(daily_returns)
    max_dd = _max_drawdown(close)
    curr_dd = _current_drawdown(close)
    sharpe_3y = _sharpe(cagr_3y, vol)
    sharpe_5y = _sharpe(cagr_5y, vol)
    rsi_14 = _rsi(close)

    sma_50 = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else None
    sma_200 = float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else None

    # Dividend history
    dividends = yf.Ticker(ticker).dividends
    last_3y_divs = dividends[dividends.index >= (date.today() - timedelta(days=3*365)).isoformat()]
    annual_div = float(last_3y_divs.sum() / 3) if not last_3y_divs.empty else 0.0
    div_yield = annual_div / current_price if current_price > 0 else 0.0

    currency = yf.Ticker(ticker).info.get("currency", "N/A")

    return {
        "ticker": ticker,
        "currency": currency,
        "current_price": current_price,
        "ath": ath,
        "current_drawdown_from_ath": round(curr_dd * 100, 2),
        "period_returns_pct": {k: round(v * 100, 2) if v is not None else None for k, v in period_returns.items()},
        "cagr_3y_pct": round(cagr_3y * 100, 2) if cagr_3y is not None else None,
        "cagr_5y_pct": round(cagr_5y * 100, 2) if cagr_5y is not None else None,
        "annualized_volatility_pct": round(vol * 100, 2),
        "sharpe_3y": round(sharpe_3y, 2) if sharpe_3y is not None else None,
        "sharpe_5y": round(sharpe_5y, 2) if sharpe_5y is not None else None,
        "max_drawdown_pct": round(max_dd * 100, 2),
        "rsi_14": round(rsi_14, 1),
        "sma_50": round(sma_50, 4) if sma_50 else None,
        "sma_200": round(sma_200, 4) if sma_200 else None,
        "price_vs_sma50_pct": round((current_price / sma_50 - 1) * 100, 2) if sma_50 else None,
        "price_vs_sma200_pct": round((current_price / sma_200 - 1) * 100, 2) if sma_200 else None,
        "annual_dividend_estimated": round(annual_div, 4),
        "dividend_yield_pct": round(div_yield * 100, 2),
        "trading_days_of_history": trading_days,
        "data_start": str(close.index[0].date()),
        "data_end": str(close.index[-1].date()),
    }

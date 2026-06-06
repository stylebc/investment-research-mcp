"""MCP server exposing the 6 investment research tools to Claude Code."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

sys.path.insert(0, str(Path(__file__).parent))

from tools import (
    resolve_isin,
    get_price_and_performance,
    get_etf_fundamentals,
    get_stock_fundamentals,
    calculate_portugal_tax,
    project_house_purchase,
)

server = Server("investment-research")

TOOL_SCHEMAS = [
    types.Tool(
        name="resolve_isin",
        description=(
            "Resolve a ticker symbol to its ISIN and determine asset type. "
            "ALWAYS call this first before any other tool. Returns isin, name, asset_type "
            "(eu_etf | us_etf | stock), and whether it is EU-listed."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Exchange ticker, e.g. 'VWCE.DE', 'NVDA', 'IHYG.L'",
                },
            },
            "required": ["ticker"],
        },
    ),
    types.Tool(
        name="get_price_and_performance",
        description=(
            "Fetch historical price data and compute performance metrics: "
            "period returns (1M/3M/6M/1Y/3Y/5Y), CAGR, annualized volatility, "
            "Sharpe ratio, max drawdown, current drawdown from ATH, RSI-14, SMA-50/200."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Exchange ticker, e.g. 'VWCE.DE' or 'NVDA'",
                },
                "period": {
                    "type": "string",
                    "description": "History period: '1y', '3y', '5y', '10y', 'max'. Default '5y'.",
                },
            },
            "required": ["ticker"],
        },
    ),
    types.Tool(
        name="get_etf_fundamentals",
        description=(
            "Fetch UCITS ETF metadata from justETF: TER, AUM, inception date, domicile, "
            "replication method, benchmark index, distribution policy, top holdings by country/sector. "
            "REQUIRES an ISIN (not a ticker). Use only for EU-listed UCITS ETFs."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "isin": {
                    "type": "string",
                    "description": "ISIN of the UCITS ETF, e.g. 'IE00BK5BQT80'",
                },
            },
            "required": ["isin"],
        },
    ),
    types.Tool(
        name="get_stock_fundamentals",
        description=(
            "Fetch valuation, growth, and analyst data for a stock or US ETF via yfinance: "
            "P/E (trailing + forward), P/S, P/B, EPS, revenue/earnings growth, profit margins, "
            "beta, 52-week range, market cap, dividend yield, analyst recommendations (6m), "
            "analyst price targets, top institutional holders."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Ticker symbol, e.g. 'NVDA', 'AAPL', 'SPHY'",
                },
            },
            "required": ["ticker"],
        },
    ),
    types.Tool(
        name="calculate_portugal_tax",
        description=(
            "Calculate Portuguese tax impact on a position under two regimes: "
            "standard 28% flat rate (Art. 72 CIRS) and IFICI 0% (former NHR 2.0 on foreign-source income). "
            "Shows capital gains tax on sale, dividend tax, net proceeds, and effective rate for both scenarios."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "cost_basis_per_share": {
                    "type": "number",
                    "description": "Average purchase price per share in the position's currency",
                },
                "current_price": {
                    "type": "number",
                    "description": "Current market price per share",
                },
                "shares": {
                    "type": "number",
                    "description": "Number of shares held",
                },
                "annual_dividends_received": {
                    "type": "number",
                    "description": "Total dividends received in the past 12 months (0 for accumulating ETFs)",
                },
                "asset_type": {
                    "type": "string",
                    "enum": ["acc_etf", "dist_etf", "stock"],
                    "description": (
                        "acc_etf: accumulating UCITS ETF (no distributions); "
                        "dist_etf: distributing UCITS ETF; "
                        "stock: individual equity"
                    ),
                },
                "domicile": {
                    "type": "string",
                    "description": "Fund/company domicile: 'IE' for Ireland (most UCITS), 'US' for US stocks/ETFs. Default 'IE'.",
                },
            },
            "required": ["cost_basis_per_share", "current_price", "shares", "annual_dividends_received", "asset_type"],
        },
    ),
    types.Tool(
        name="project_house_purchase",
        description=(
            "Project portfolio growth toward a Portuguese house purchase target. "
            "Shows year-by-year projections (2026–2035) in three scenarios: conservative, base, optimistic. "
            "Switches to a lower de-risk return from de_risk_year onward (capital preservation phase)."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "portfolio_value_eur": {
                    "type": "number",
                    "description": "Current total portfolio value in EUR",
                },
                "monthly_contribution_eur": {
                    "type": "number",
                    "description": "Monthly savings/investment added to portfolio",
                },
                "target_price_eur": {
                    "type": "number",
                    "description": "Target house price in EUR (e.g. 500000 for €500K)",
                },
                "expected_annual_return_pct": {
                    "type": "number",
                    "description": "Expected annual portfolio return in % (e.g. 8 for 8%)",
                },
                "de_risk_year": {
                    "type": "integer",
                    "description": "Year to start de-risking (switching to lower-return capital preservation). Default 2028.",
                },
                "de_risk_return_pct": {
                    "type": "number",
                    "description": "Annual return % during de-risk phase (bonds/cash). Default 3.0.",
                },
            },
            "required": ["portfolio_value_eur", "monthly_contribution_eur", "target_price_eur", "expected_annual_return_pct"],
        },
    ),
]

DISPATCH = {
    "resolve_isin": lambda args: resolve_isin(**args),
    "get_price_and_performance": lambda args: get_price_and_performance(**args),
    "get_etf_fundamentals": lambda args: get_etf_fundamentals(**args),
    "get_stock_fundamentals": lambda args: get_stock_fundamentals(**args),
    "calculate_portugal_tax": lambda args: calculate_portugal_tax(**args),
    "project_house_purchase": lambda args: project_house_purchase(**args),
}


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return TOOL_SCHEMAS


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    fn = DISPATCH.get(name)
    if fn is None:
        return [types.TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]
    try:
        result = fn(arguments)
    except Exception as exc:
        result = {"error": str(exc)}
    return [types.TextContent(type="text", text=json.dumps(result, default=str, ensure_ascii=False))]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())

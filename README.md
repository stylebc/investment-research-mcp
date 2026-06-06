# investment-research-mcp

Local MCP server that brings real-time investment research tools into Claude Code. Ask Claude about any stock or EU ETF in plain language — it calls the tools and answers inline.

Covers performance metrics, justETF fundamentals, Portuguese tax impact (standard 28% vs IFICI 0%), and a Lisbon house purchase projection.

---

## What it does

| Tool | Data source | Returns |
|---|---|---|
| `resolve_isin` | yfinance + justETF | ISIN + asset type for any ticker |
| `get_price_and_performance` | yfinance | Returns 1M–5Y, CAGR, Sharpe, drawdown, RSI |
| `get_etf_fundamentals` | justETF | TER, AUM, holdings, country/sector breakdown |
| `get_stock_fundamentals` | yfinance | P/E, revenue growth, margins, analyst targets |
| `calculate_portugal_tax` | custom | Standard 28% vs IFICI 0% comparison table |
| `project_house_purchase` | custom | Year-by-year portfolio projection 2026–2035 |

Supports EU UCITS ETFs (VWCE.DE, VAGF.DE, JGPI.DE, IHYG.L) and US stocks/ETFs (NVDA, AAPL, SPHY).

---

## Requirements

- macOS with [Homebrew](https://brew.sh)
- Python 3.12 — `brew install python@3.12`
- [Claude Code CLI](https://claude.ai/code) — installed and authenticated

---

## Install

```bash
git clone https://github.com/stylebc/investment-research-mcp.git
bash investment-research-mcp/install.sh
```

The script creates a Python 3.12 venv, installs dependencies, and registers the MCP server **scoped to this directory only** — it won't appear in unrelated Claude Code sessions.

Verify:
```bash
claude mcp list
# investment-research  local  ✓ Connected
```

---

## Usage

Open Claude Code from the directory where you installed it, then just describe what you need:

**Performance check**
```
Research VWCE.DE — 5-year performance and justETF structure.
```

**Tax impact**
```
Calculate Portugal tax on my VWCE position:
200 shares, €110 cost basis, accumulating ETF.
```

**House purchase projection**
```
Project my €150K portfolio toward a €500K Lisbon house.
I contribute €2K/month and expect 8% annual returns.
```

**Full research**
```
Research NVDA — performance, fundamentals, Portugal tax at $850
cost basis for 10 shares, and house projection assuming this
position is €40K of a €200K total portfolio targeting €500K.
```

---

## Uninstall

```bash
claude mcp remove investment-research --scope local
```

"""Portugal tax calculations for investment positions.

Two regimes:
  - standard: 28% flat tax on capital gains and dividends (Art. 72 CIRS)
  - ifici:    0% on foreign-source capital gains and dividends (IFICI / former NHR 2.0)
              Irish-domiciled ETFs and US stocks qualify as foreign source.
              15% WHT may apply to US-source dividends via DTA (reducible to 0% for stocks
              under IFICI, but withheld at source by broker).

asset_type values:
  - "acc_etf":  accumulating UCITS ETF (no distributions; taxed only on sale)
  - "dist_etf": distributing UCITS ETF (dividends taxed annually + capital gain on sale)
  - "stock":    individual equity (dividends + capital gain on sale)
"""

from __future__ import annotations

STANDARD_RATE = 0.28
IFICI_RATE = 0.0
US_DTA_WITHHOLDING = 0.15  # US→Portugal DTA: 15% WHT on dividends


def calculate_portugal_tax(
    cost_basis_per_share: float,
    current_price: float,
    shares: float,
    annual_dividends_received: float,
    asset_type: str,
    domicile: str = "IE",  # "IE" = Ireland, "US" = United States
) -> dict:
    """Compute tax impact under standard (28%) and IFICI (0%) regimes.

    Returns:
        {
            "position_summary": {...},
            "standard_28pct": {...},
            "ifici_0pct": {...},
            "tax_saving_with_ifici": float,
            "notes": [str],
        }
    """
    total_cost = cost_basis_per_share * shares
    current_value = current_price * shares
    unrealized_gain = current_value - total_cost
    gain_is_positive = unrealized_gain > 0

    notes: list[str] = []

    # ---- Standard regime (28%) ----
    if gain_is_positive:
        cg_tax_standard = unrealized_gain * STANDARD_RATE
    else:
        cg_tax_standard = 0.0
        notes.append("Unrealized loss: no capital gains tax under either regime on this position.")

    if asset_type in ("dist_etf", "stock"):
        div_tax_standard = annual_dividends_received * STANDARD_RATE
    else:
        div_tax_standard = 0.0

    net_proceeds_standard = current_value - cg_tax_standard
    total_tax_standard = cg_tax_standard + div_tax_standard

    # ---- IFICI regime (0% on foreign source) ----
    cg_tax_ifici = 0.0
    if asset_type in ("dist_etf", "stock") and domicile == "US":
        # US-source dividends: 15% WHT at source (already withheld by broker)
        # Under IFICI, no additional Portuguese tax, but 15% already gone
        div_tax_ifici = annual_dividends_received * US_DTA_WITHHOLDING
        notes.append(
            "US-source dividends: 15% withholding tax applies at source under US-Portugal DTA "
            "(already withheld by broker). No additional Portuguese tax under IFICI."
        )
    else:
        div_tax_ifici = 0.0

    net_proceeds_ifici = current_value - cg_tax_ifici
    total_tax_ifici = cg_tax_ifici + div_tax_ifici

    tax_saving = total_tax_standard - total_tax_ifici

    if asset_type == "acc_etf":
        notes.append(
            "Accumulating ETF: no annual dividend tax drag — internal reinvestment is not a taxable event "
            "under either regime. Only the capital gain on eventual sale is taxed."
        )

    if asset_type == "dist_etf" and domicile == "IE":
        notes.append(
            "Irish-domiciled distributing ETF: dividends qualify as foreign-source income under IFICI (0%). "
            "Under standard regime, 28% applies to each distribution."
        )

    effective_rate_standard = total_tax_standard / current_value * 100 if current_value > 0 else 0
    effective_rate_ifici = total_tax_ifici / current_value * 100 if current_value > 0 else 0

    return {
        "position_summary": {
            "shares": shares,
            "cost_basis_per_share": round(cost_basis_per_share, 4),
            "current_price": round(current_price, 4),
            "total_cost": round(total_cost, 2),
            "current_value": round(current_value, 2),
            "unrealized_gain": round(unrealized_gain, 2),
            "unrealized_gain_pct": round(unrealized_gain / total_cost * 100, 2) if total_cost > 0 else 0,
            "annual_dividends_received": round(annual_dividends_received, 2),
        },
        "standard_28pct": {
            "capital_gains_tax": round(cg_tax_standard, 2),
            "dividend_tax_annual": round(div_tax_standard, 2),
            "total_tax_on_sale": round(total_tax_standard, 2),
            "net_proceeds_after_cg_tax": round(net_proceeds_standard, 2),
            "effective_rate_pct": round(effective_rate_standard, 2),
        },
        "ifici_0pct": {
            "capital_gains_tax": round(cg_tax_ifici, 2),
            "dividend_withholding_at_source": round(div_tax_ifici, 2),
            "total_tax_on_sale": round(total_tax_ifici, 2),
            "net_proceeds_after_cg_tax": round(net_proceeds_ifici, 2),
            "effective_rate_pct": round(effective_rate_ifici, 2),
        },
        "tax_saving_with_ifici": round(tax_saving, 2),
        "asset_type": asset_type,
        "domicile": domicile,
        "notes": notes,
    }

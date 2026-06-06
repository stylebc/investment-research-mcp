"""Project portfolio growth toward a Portuguese house purchase target."""

from __future__ import annotations

from datetime import date


START_YEAR = date.today().year


def project_house_purchase(
    portfolio_value_eur: float,
    monthly_contribution_eur: float,
    target_price_eur: float,
    expected_annual_return_pct: float,
    de_risk_year: int = 2028,
    de_risk_return_pct: float = 3.0,
) -> dict:
    """Project portfolio value year by year and identify when the house target is reached.

    From de_risk_year onward, switches to a capital-preservation return (bonds/cash).

    Returns:
        {
            "target_price_eur": float,
            "scenarios": {
                "conservative": [...],
                "base": [...],
                "optimistic": [...],
            },
            "years_to_target": {"conservative": int|None, "base": int|None, "optimistic": int|None},
            "notes": [str],
        }
    """
    scenarios = {
        "conservative": expected_annual_return_pct - 2.0,
        "base": expected_annual_return_pct,
        "optimistic": expected_annual_return_pct + 2.0,
    }

    results: dict[str, list[dict]] = {}
    years_to_target: dict[str, int | None] = {}

    for label, annual_pct in scenarios.items():
        monthly_rate = annual_pct / 100 / 12
        de_risk_monthly = de_risk_return_pct / 100 / 12
        rows: list[dict] = []
        value = portfolio_value_eur
        reached: int | None = None

        for yr in range(START_YEAR, START_YEAR + 10):
            rate = de_risk_monthly if yr >= de_risk_year else monthly_rate
            for _ in range(12):
                value = value * (1 + rate) + monthly_contribution_eur
            rows.append({
                "year": yr,
                "projected_value_eur": round(value, 0),
                "target_eur": round(target_price_eur, 0),
                "gap_eur": round(target_price_eur - value, 0),
                "on_track": value >= target_price_eur,
                "de_risked": yr >= de_risk_year,
            })
            if reached is None and value >= target_price_eur:
                reached = yr

        results[label] = rows
        years_to_target[label] = reached

    notes = [
        f"De-risk phase begins {de_risk_year}: return assumption drops to {de_risk_return_pct}% "
        f"(capital preservation via bonds/cash before purchase).",
        "Monthly contributions are added at end of each month.",
        "Projections are pre-tax; apply IFICI or standard 28% regime to final sale proceeds.",
        "Lisbon/Greater Lisbon house prices reference: €400K–€700K depending on location and size (2026).",
    ]

    return {
        "inputs": {
            "portfolio_value_eur": portfolio_value_eur,
            "monthly_contribution_eur": monthly_contribution_eur,
            "target_price_eur": target_price_eur,
            "base_annual_return_pct": expected_annual_return_pct,
            "de_risk_year": de_risk_year,
            "de_risk_return_pct": de_risk_return_pct,
        },
        "scenarios": results,
        "years_to_target": years_to_target,
        "notes": notes,
    }

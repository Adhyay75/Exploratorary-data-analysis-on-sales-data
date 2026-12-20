"""Human-readable findings and export helpers."""

from __future__ import annotations

from collections.abc import Mapping

import pandas as pd

DEFAULT_CURRENCY = "INR"
CURRENCY_OPTIONS = ("INR", "USD", "EUR", "GBP", "CAD", "AUD", "Other")
CURRENCY_LABELS = {
    "INR": "Indian rupee (₹)", "USD": "US dollar ($)", "EUR": "Euro (€)",
    "GBP": "British pound (£)", "CAD": "Canadian dollar (CA$)",
    "AUD": "Australian dollar (A$)", "Other": "Other",
}
CURRENCY_SYMBOLS = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£", "CAD": "CA$", "AUD": "A$"}


def currency_symbol(currency: str) -> str:
    return CURRENCY_SYMBOLS.get(currency, currency)


def format_currency(value: float | int, currency: str, decimal_places: int = 2) -> str:
    """Format INR with lakh/crore grouping and other currencies conventionally."""
    amount = f"{abs(float(value)):.{decimal_places}f}"
    whole, _, fraction = amount.partition(".")
    if currency == "INR" and len(whole) > 3:
        tail, prefix = whole[-3:], whole[:-3]
        groups = []
        while prefix:
            groups.insert(0, prefix[-2:])
            prefix = prefix[:-2]
        whole = ",".join([*groups, tail])
    else:
        whole = f"{int(whole):,}"
    rendered = whole + (f".{fraction}" if decimal_places else "")
    sign = "-" if float(value) < 0 else ""
    symbol = CURRENCY_SYMBOLS.get(currency)
    return f"{sign}{symbol}{rendered}" if symbol else f"{currency} {sign}{rendered}"


def _money(value: float | int | None, currency: str) -> str:
    return "Not available" if value is None or pd.isna(value) else format_currency(value, currency)


def findings_markdown(
    data: pd.DataFrame,
    metrics: Mapping[str, float | int | str | None],
    quality: Mapping[str, int | float],
    currency: str = DEFAULT_CURRENCY,
    period_change: float | None = None,
) -> str:
    """Build a concise report that distinguishes observations from causes."""
    lines = ["# Sales data exploration", "", "## Snapshot", "",
             f"- Revenue: **{_money(metrics.get('revenue'), currency)}**",
             f"- Order measure: **{metrics.get('orders', 0):,} {metrics.get('order_basis', '')}**",
             f"- Units: **{metrics.get('units') if metrics.get('units') is not None else 'Not available'}**",
             f"- Average order value: **{_money(metrics.get('average_order_value'), currency)}**"]
    if period_change is not None:
        lines.append(f"- Latest month versus previous month: **{period_change:+.1f}%**")
    if metrics.get("gross_profit") is not None:
        margin = metrics.get("gross_margin_percent")
        margin_text = f" ({margin:.1f}% margin)" if margin is not None else " (margin unavailable)"
        lines.append(f"- Estimated gross profit: **{_money(metrics.get('gross_profit'), currency)}**{margin_text}")
    if metrics.get("discount_total") is not None:
        lines.append(f"- Recorded discount amount: **{_money(metrics.get('discount_total'), currency)}**")
    if metrics.get("return_rate_percent") is not None:
        lines.append(f"- Rows marked as returned: **{metrics.get('return_rate_percent'):.1f}%**")

    lines.extend(["", "## Standout segments", ""])
    segment_lines: list[str] = []
    for dimension in ("product", "category", "region"):
        if dimension in data and "revenue" in data:
            top = data.assign(**{dimension: data[dimension].fillna("Unspecified")}).groupby(dimension)["revenue"].sum().sort_values(ascending=False)
            if not top.empty:
                segment_lines.append(f"- Highest revenue {dimension}: **{top.index[0]}** ({_money(float(top.iloc[0]), currency)})")
    lines.extend(segment_lines or ["- No segment fields were mapped."])
    lines.extend(["", "## Data quality", "",
                  f"- Rows analyzed: {quality.get('rows_after_duplicate_option', len(data)):,}",
                  f"- Exact duplicate rows found: {quality.get('exact_duplicate_rows', 0):,}",
                  f"- Fully blank rows: {quality.get('blank_rows', 0):,}",
                  f"- Missing cells: {quality.get('missing_cells', 0):,} ({quality.get('missing_percent', 0):.1f}%)"])
    if quality.get("invalid_revenue", 0):
        lines.append(f"- Rows without usable revenue: {quality['invalid_revenue']:,}.")
    if quality.get("invalid_dates", 0):
        lines.append(f"- Rows without a usable date: {quality['invalid_dates']:,}; excluded from time-based views.")
    if metrics.get("order_basis") == "rows (order proxy)":
        lines.append("- Order IDs were not available, so row count is used as a transaction proxy.")
    lines.extend(["", "## Reading this report", "",
                  "These are descriptive patterns in the uploaded data. They do not establish why a change happened. Revenue is used as supplied, or derived from quantity × unit price when revenue is absent. Discount values are reported separately and are not subtracted from revenue."])
    return "\n".join(lines)


def csv_bytes(data: pd.DataFrame) -> bytes:
    return data.to_csv(index=False).encode("utf-8-sig")

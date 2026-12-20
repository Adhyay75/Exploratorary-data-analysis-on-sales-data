"""Reusable KPI and breakdown calculations for normalized sales rows."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _number(data: pd.DataFrame, column: str) -> float:
    return float(data[column].sum()) if column in data else 0.0


def kpi_summary(data: pd.DataFrame) -> dict[str, float | int | str | None]:
    """Calculate headline metrics without overstating row counts as orders."""
    revenue_available = "revenue" in data and data["revenue"].notna().any()
    if "order_id" in data and data["order_id"].notna().any():
        order_count = int(data["order_id"].nunique(dropna=True))
        order_basis = "distinct orders"
    else:
        order_count = int(data["revenue"].notna().sum()) if "revenue" in data else int(len(data))
        order_basis = "rows (order proxy)"
    revenue = float(data["revenue"].sum(min_count=1)) if revenue_available else None
    result: dict[str, float | int | str | None] = {
        "revenue": revenue,
        "orders": order_count,
        "order_basis": order_basis,
        "units": _number(data, "quantity") if "quantity" in data else None,
        "average_order_value": revenue / order_count if revenue is not None and order_count else None,
        "mean_sales": float(np.nanmean(data["revenue"].to_numpy(dtype=float))) if revenue_available else None,
        "median_sales": float(np.nanmedian(data["revenue"].to_numpy(dtype=float))) if revenue_available else None,
        "sales_std": float(np.nanstd(data["revenue"].to_numpy(dtype=float), ddof=1)) if revenue_available and data["revenue"].notna().sum() > 1 else None,
        "gross_profit": _number(data, "gross_profit") if "gross_profit" in data else None,
        "gross_margin_percent": 100 * _number(data, "gross_profit") / revenue if "gross_profit" in data and revenue else None,
        "discount_total": _number(data, "discount") if "discount" in data else None,
        "return_rate_percent": 100 * float(data["return_flag"].dropna().mean()) if "return_flag" in data and data["return_flag"].notna().any() else None,
    }
    return result


def dimension_summary(data: pd.DataFrame, dimension: str, top_n: int = 12) -> pd.DataFrame:
    """Summarize revenue and transaction-level distribution by a dimension."""
    if dimension not in data or "revenue" not in data:
        return pd.DataFrame()
    frame = data[[dimension, "revenue"]].copy()
    frame[dimension] = frame[dimension].fillna("Unspecified").astype(str)
    grouped = frame.groupby(dimension, dropna=False)["revenue"]
    summary = grouped.agg(
        revenue="sum", rows="count",
        mean=lambda values: float(np.nanmean(values.to_numpy(dtype=float))) if values.notna().any() else np.nan,
        median=lambda values: float(np.nanmedian(values.to_numpy(dtype=float))) if values.notna().any() else np.nan,
        std=lambda values: float(np.nanstd(values.to_numpy(dtype=float), ddof=1)) if values.notna().sum() > 1 else np.nan,
    ).reset_index()
    total = summary["revenue"].sum()
    summary["revenue_share_percent"] = summary["revenue"].div(total).mul(100) if total else 0.0
    return summary.sort_values("revenue", ascending=False).head(top_n).reset_index(drop=True)


def time_summary(data: pd.DataFrame, frequency: str = "month") -> pd.DataFrame:
    """Aggregate rows by month, quarter, or year for trend charts."""
    if "date" not in data or "revenue" not in data:
        return pd.DataFrame()
    dated = data.loc[data["date"].notna()].copy()
    if dated.empty:
        return pd.DataFrame()
    periods = {"month": "M", "quarter": "Q", "year": "Y"}
    rule = periods.get(frequency, "M")
    dated["period"] = dated["date"].dt.to_period(rule).dt.start_time
    agg = {"revenue": "sum"}
    if "quantity" in dated:
        agg["quantity"] = "sum"
    if "order_id" in dated and dated["order_id"].notna().any():
        agg["order_id"] = "nunique"
    else:
        agg["revenue"] = ["sum", "count"]
    result = dated.groupby("period").agg(agg)
    if isinstance(result.columns, pd.MultiIndex):
        result.columns = ["_".join(str(part) for part in col if part) for col in result.columns]
    result = result.reset_index()
    if "order_id" in result:
        result = result.rename(columns={"order_id": "orders"})
    elif "revenue_count" in result:
        result = result.rename(columns={"revenue_sum": "revenue", "revenue_count": "orders_proxy"})
    return result


def seasonality_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Average revenue by calendar month, requiring at least two years."""
    if "date" not in data or "revenue" not in data:
        return pd.DataFrame()
    dated = data.loc[data["date"].notna() & data["revenue"].notna()].copy()
    if dated["date"].dt.year.nunique() < 2:
        return pd.DataFrame()
    dated["calendar_month"] = dated["date"].dt.month
    monthly = dated.groupby(["calendar_month", dated["date"].dt.year.rename("year")])["revenue"].sum().reset_index()
    result = monthly.groupby("calendar_month")["revenue"].agg(
        average_revenue="mean", median_revenue="median", years_observed="count"
    ).reset_index()
    return result


def period_change(data: pd.DataFrame) -> float | None:
    """Return latest versus preceding period revenue change, where meaningful."""
    summary = time_summary(data, "month")
    if len(summary) < 2 or "revenue" not in summary:
        return None
    previous = float(summary.iloc[-2]["revenue"])
    current = float(summary.iloc[-1]["revenue"])
    return (current - previous) / abs(previous) * 100 if previous else None


def event_rows(raw_events: str) -> list[tuple[pd.Timestamp, str]]:
    """Parse optional events as `YYYY-MM-DD: label; ...`, ignoring bad rows."""
    events: list[tuple[pd.Timestamp, str]] = []
    for item in raw_events.split(";"):
        if ":" not in item:
            continue
        date_text, label = item.split(":", 1)
        date = pd.to_datetime(date_text.strip(), errors="coerce")
        if pd.notna(date) and label.strip():
            events.append((date, label.strip()))
    return events

"""Flexible field suggestions and normalization for common sales exports."""

from __future__ import annotations

import re
from collections.abc import Mapping

import numpy as np
import pandas as pd

ROLES: dict[str, str] = {
    "date": "Date", "revenue": "Revenue / sales", "quantity": "Quantity / units",
    "unit_price": "Unit price", "order_id": "Order ID", "product": "Product",
    "category": "Category", "region": "Region", "customer": "Customer",
    "unit_cost": "Unit cost", "discount": "Discount amount", "return_flag": "Return status",
}

ALIASES: dict[str, tuple[str, ...]] = {
    "date": ("date", "order date", "transaction date", "invoice date", "purchase date", "created at"),
    "revenue": ("revenue", "sales", "net sales", "gross sales", "amount", "total amount", "line total", "total price", "sales amount"),
    "quantity": ("quantity", "qty", "units", "unit sold", "units sold", "items"),
    "unit_price": ("unit price", "price per unit", "selling price", "price", "unit sales price"),
    "order_id": ("order id", "order number", "invoice id", "transaction id", "receipt", "order no"),
    "product": ("product", "product name", "item", "item name", "sku name", "description"),
    "category": ("category", "product category", "department", "product type", "class"),
    "region": ("region", "territory", "market", "state", "city", "country", "location"),
    "customer": ("customer", "customer name", "client", "account", "buyer"),
    "unit_cost": ("unit cost", "cost per unit", "product cost", "cost"),
    "discount": ("discount amount", "discount value", "discount", "markdown amount"),
    "return_flag": ("returned", "return status", "is returned", "refund status", "return flag"),
}


def _key(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).strip().lower()).strip()


def suggest_mapping(columns: list[object]) -> dict[str, str | None]:
    """Match common header aliases and recognizable name fragments."""
    normalized = {_key(column): str(column) for column in columns}
    result: dict[str, str | None] = {}
    for role, aliases in ALIASES.items():
        matches = [normalized[_key(alias)] for alias in aliases if _key(alias) in normalized]
        if not matches:
            matches = [str(column) for column in columns
                       if any(_key(alias) in _key(column) for alias in aliases)]
        result[role] = matches[0] if matches else None
    return result


def _numeric(series: pd.Series) -> pd.Series:
    values = series.astype("string").str.strip()
    negative = values.str.match(r"^\(.*\)$", na=False)
    values = values.str.replace(r"[,$£€₹%\s]", "", regex=True)
    values = values.str.replace(r"^\((.*)\)$", r"\1", regex=True)
    parsed = pd.to_numeric(values, errors="coerce")
    parsed.loc[negative] = -parsed.loc[negative].abs()
    return parsed


def _truthy(series: pd.Series) -> pd.Series:
    yes = {"1", "true", "yes", "y", "returned", "refund", "refunded"}
    no = {"0", "false", "no", "n", "not returned", "none", ""}
    values = series.astype("string").str.strip().str.lower()
    mapped = values.map(lambda value: True if value in yes else False if value in no else pd.NA)
    return mapped.astype("boolean")


def normalize_sales_data(
    raw: pd.DataFrame,
    mapping: Mapping[str, str | None],
    remove_duplicates: bool = False,
) -> tuple[pd.DataFrame, dict[str, int | float]]:
    """Create canonical columns, derive revenue when possible, and report quality."""
    source = raw.copy()
    source.columns = [str(column) for column in source.columns]
    for column in source.select_dtypes(include=["object", "string"]).columns:
        source[column] = source[column].replace(r"^\s*$", pd.NA, regex=True)
    blank_rows = int(source.isna().all(axis=1).sum())
    source = source.dropna(how="all").copy()
    exact_duplicates = int(source.duplicated().sum())
    if remove_duplicates:
        source = source.drop_duplicates().copy()

    data = pd.DataFrame(index=source.index)
    for role, source_column in mapping.items():
        if source_column and source_column in source.columns:
            data[role] = source[source_column]
    for role in ("date", "order_id", "product", "category", "region", "customer"):
        if role in data:
            data[role] = data[role].replace(r"^\s*$", pd.NA, regex=True)
    for role in ("revenue", "quantity", "unit_price", "unit_cost", "discount"):
        if role in data:
            data[role] = _numeric(data[role])
    if "date" in data:
        data["date"] = pd.to_datetime(data["date"], errors="coerce")
    if "return_flag" in data:
        data["return_flag"] = _truthy(data["return_flag"])

    if "revenue" not in data and {"quantity", "unit_price"}.issubset(data.columns):
        data["revenue"] = data["quantity"] * data["unit_price"]
    if "revenue" in data:
        data["revenue"] = data["revenue"].astype(float)
    if {"unit_cost", "quantity"}.issubset(data.columns):
        data["estimated_cost"] = data["unit_cost"] * data["quantity"]
    elif "unit_cost" in data:
        data["estimated_cost"] = data["unit_cost"]
    if "revenue" in data and "estimated_cost" in data:
        data["gross_profit"] = data["revenue"] - data["estimated_cost"]

    quality: dict[str, int | float] = {
        "input_rows": int(len(raw)), "rows_after_duplicate_option": int(len(source)),
        "exact_duplicate_rows": exact_duplicates,
        "missing_cells": int(source.isna().sum().sum()),
        "blank_rows": blank_rows,
        "invalid_dates": int(data["date"].isna().sum()) if "date" in data else 0,
        "invalid_revenue": int(data["revenue"].isna().sum()) if "revenue" in data else 0,
        "negative_revenue_rows": int((data["revenue"] < 0).sum()) if "revenue" in data else 0,
    }
    if "return_flag" in data:
        quality["unrecognized_return_flags"] = int(data["return_flag"].isna().sum())
    quality["missing_percent"] = round(100 * quality["missing_cells"] / max(source.size, 1), 1)
    return data.reset_index(drop=True), quality

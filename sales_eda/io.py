"""Input readers and a small in-memory dataset for trying the dashboard."""

from __future__ import annotations

from io import BytesIO
from typing import BinaryIO

import numpy as np
import pandas as pd


def read_csv_file(file: BinaryIO) -> pd.DataFrame:
    """Read a CSV with common encodings and let pandas infer its delimiter."""
    file.seek(0)
    try:
        return pd.read_csv(file, sep=None, engine="python", encoding="utf-8-sig")
    except UnicodeDecodeError:
        file.seek(0)
        return pd.read_csv(file, sep=None, engine="python", encoding="latin-1")


def read_excel_file(file: BinaryIO, sheet_name: str | int = 0, engine: str = "openpyxl") -> pd.DataFrame:
    """Read one worksheet from an XLSX or XLS workbook."""
    file.seek(0)
    return pd.read_excel(file, sheet_name=sheet_name, engine=engine)


def excel_sheet_names(file: BinaryIO, engine: str = "openpyxl") -> list[str]:
    file.seek(0)
    return pd.ExcelFile(file, engine=engine).sheet_names


def sample_sales_data() -> pd.DataFrame:
    """Return a deterministic, generic line-item dataset for a first look."""
    rng = np.random.default_rng(17)
    dates = pd.date_range("2023-01-01", "2025-12-31", freq="D")
    dates = np.repeat(rng.choice(dates, size=360, replace=True), 2)
    products = np.array(["Desk lamp", "Water bottle", "Notebook", "Backpack", "Headphones"])
    categories = {
        "Desk lamp": "Home", "Water bottle": "Accessories", "Notebook": "Stationery",
        "Backpack": "Accessories", "Headphones": "Electronics",
    }
    regions = np.array(["North", "South", "East", "West"])
    product = rng.choice(products, size=len(dates), p=[.16, .24, .22, .20, .18])
    quantity = rng.integers(1, 6, size=len(dates))
    prices = {"Desk lamp": 2499.0, "Water bottle": 799.0, "Notebook": 149.0,
              "Backpack": 3499.0, "Headphones": 6999.0}
    unit_price = np.array([prices[name] for name in product]) * rng.uniform(.9, 1.12, len(dates))
    discount = np.where(rng.random(len(dates)) < .18, unit_price * quantity * .1, 0).round(2)
    revenue = (unit_price * quantity - discount).round(2)
    order_ids = [f"ORD-{i // 2 + 1000:05d}" for i in range(len(dates))]
    return pd.DataFrame({
        "Order Date": pd.to_datetime(dates), "Order ID": order_ids,
        "Product Name": product, "Category": [categories[name] for name in product],
        "Region": rng.choice(regions, size=len(dates)), "Units": quantity,
        "Net Sales": revenue, "Unit Cost": (unit_price * .48).round(2),
        "Discount Amount": discount,
        "Returned": np.where(rng.random(len(dates)) < .035, "Yes", "No"),
    }).sort_values("Order Date", ignore_index=True)

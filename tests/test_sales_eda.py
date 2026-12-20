from __future__ import annotations

import unittest
from pathlib import Path

import pandas as pd

from sales_eda import charts
from sales_eda.analysis import (
    dimension_summary,
    kpi_summary,
    seasonality_summary,
    time_summary,
)
from sales_eda.io import read_csv_file
from sales_eda.report import DEFAULT_CURRENCY, findings_markdown, format_currency
from sales_eda.schema import normalize_sales_data, suggest_mapping

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "sample_sales_data.csv"


class SalesEdaIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with SAMPLE.open("rb") as stream:
            cls.raw = read_csv_file(stream)
        cls.mapping = suggest_mapping(list(cls.raw.columns))
        cls.data, cls.quality = normalize_sales_data(cls.raw, cls.mapping)

    def test_sample_csv_maps_and_reports_data_quality(self) -> None:
        self.assertEqual(len(self.raw), 26)
        self.assertEqual(self.mapping["date"], "Order Date")
        self.assertEqual(self.mapping["revenue"], "Net Sales")
        self.assertEqual(self.quality["exact_duplicate_rows"], 1)
        self.assertEqual(self.quality["missing_cells"], 1)
        self.assertEqual(self.quality["invalid_revenue"], 0)

    def test_duplicate_removal_is_optional_and_exact(self) -> None:
        cleaned, quality = normalize_sales_data(self.raw, self.mapping, remove_duplicates=True)
        self.assertEqual(len(cleaned), 25)
        self.assertEqual(quality["exact_duplicate_rows"], 1)

    def test_headline_metrics_count_distinct_orders(self) -> None:
        metrics = kpi_summary(self.data)
        self.assertEqual(metrics["orders"], 24)
        self.assertEqual(metrics["order_basis"], "distinct orders")
        self.assertGreater(metrics["revenue"], 0)
        self.assertIsNotNone(metrics["average_order_value"])
        self.assertAlmostEqual(metrics["return_rate_percent"], 100 / 26)

    def test_segment_statistics_and_charts_have_all_mapped_dimensions(self) -> None:
        products = dimension_summary(self.data, "product")
        categories = dimension_summary(self.data, "category")
        regions = dimension_summary(self.data, "region")
        self.assertIn("Headphones", products["product"].tolist())
        self.assertEqual(set(categories["category"]), {"Accessories", "Electronics", "Home", "Stationery"})
        self.assertIn("West", regions["region"].tolist())
        self.assertTrue(categories["mean"].notna().all())
        self.assertTrue(categories["median"].notna().all())
        self.assertTrue(categories.loc[categories["rows"] > 1, "std"].notna().all())

    def test_monthly_trend_seasonality_and_report(self) -> None:
        monthly = time_summary(self.data)
        seasonal = seasonality_summary(self.data)
        report = findings_markdown(self.data, kpi_summary(self.data), self.quality)
        self.assertEqual(len(monthly), 24)
        self.assertEqual(len(seasonal), 12)
        self.assertIn("## Data quality", report)
        self.assertIn("Fully blank rows", report)

    def test_revenue_can_be_derived_from_units_and_unit_price(self) -> None:
        raw = pd.DataFrame({"qty": [2, 3], "price each": [5.0, 4.0]})
        mapping = suggest_mapping(list(raw.columns))
        data, _ = normalize_sales_data(raw, mapping)
        self.assertEqual(data["revenue"].tolist(), [10.0, 12.0])
        self.assertEqual(kpi_summary(data)["orders"], 2)
        self.assertEqual(kpi_summary(data)["order_basis"], "rows (order proxy)")

    def test_currency_defaults_to_inr_and_uses_indian_grouping(self) -> None:
        self.assertEqual(DEFAULT_CURRENCY, "INR")
        self.assertEqual(format_currency(1234567.8, "INR"), "₹12,34,567.80")
        self.assertEqual(format_currency(1234567.8, "USD"), "$1,234,567.80")

    def test_revenue_chart_hover_shows_month_value_and_signed_change(self) -> None:
        monthly = pd.DataFrame({
            "period": pd.to_datetime(["2024-06-01", "2024-07-01", "2024-08-01", "2024-09-01"]),
            "revenue": [100, 75, 110, -15],
        })
        figure = charts.interactive_trend_chart(monthly, "INR")
        trace = figure.data[0]
        self.assertEqual(trace.customdata[0][0], "₹100")
        self.assertEqual(trace.customdata[1][1], "-₹25")
        self.assertEqual(trace.customdata[1][2], "-25.0%")
        self.assertEqual(trace.customdata[2][1], "+₹35")
        self.assertEqual(trace.customdata[2][2], "+46.7%")
        self.assertEqual(trace.customdata[3][0], "-₹15")
        self.assertEqual(trace.customdata[3][1], "-₹125")
        self.assertEqual(trace.customdata[3][2], "-113.6%")
        self.assertIn("Month", trace.hovertemplate)
        self.assertIn("Change vs previous month", trace.hovertemplate)


if __name__ == "__main__":
    unittest.main()

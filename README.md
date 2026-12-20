# Sales Signals: Exploratory Data Analysis

A reusable app for exploring sales data from CSV, TSV, Excel `.xlsx`, and legacy `.xls` files. It suggests column mappings, standardizes common fields, and adapts its summaries to the data available.

## Start the app

Use Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser. Choose **Explore a sample dataset** to try it, or upload your own file. Uploads are processed by the Streamlit app you run and are not saved by this project.

## What it analyzes

- Headline revenue, order count, average order value, units, and month-over-month change.
- Product, category, and region revenue, revenue share, and mean/median/standard deviation of line-item sales.
- Monthly trends and month-of-year seasonality when at least two years of dated sales exist.
- Interactive monthly revenue chart: hover over a point to see that month's revenue and the signed amount/percentage change from the previous month.
- Optional gross profit/margin, discount totals, and return rate when matching fields are available.
- Missing cells, exact duplicates, invalid dates, and negative revenue rows.
- Downloadable Markdown findings and cleaned CSV.

The dashboard defaults to Indian rupees (`₹`) and Indian lakh/crore digit grouping. The dummy CSV uses sample INR amounts. You can select another currency for display, but the app does not convert values.

## Flexible file mapping

Column suggestions recognize common names such as `Order Date`, `Net Sales`, `Qty`, `Product Name`, `Region`, and `Order ID`. Confirm or change them in the sidebar. The app needs either a revenue/sales field, or both quantity and unit price. Without an order ID, rows are used as an order-count proxy and labelled accordingly.

Revenue is used as supplied, or derived as quantity × unit price. Discount is shown separately and is not subtracted because exports may already contain net sales. Costs and returns are only summarized when the mapped source data supports them. Currency is a display label; values are not converted.

## Event annotations

Timeline markers are optional. Enter date and label pairs like `2020-03-11: Event name; 2021-01-01: Second event`. Use dates appropriate to the dataset's market. Markers add context to the chart and do not establish cause and effect.

## Project structure

```text
app.py                  Streamlit upload, mapping, dashboard, downloads
sales_eda/io.py         CSV/Excel input and sample data
sales_eda/schema.py     Field suggestions, normalization, quality checks
sales_eda/analysis.py   Reusable metrics and time/dimension summaries
sales_eda/charts.py     Matplotlib breakdowns and interactive Plotly trend
sales_eda/report.py     Markdown report and CSV export helpers
PROJECT_PLAN.md         Project scope, data rules, and build plan
```

Read [PROJECT_PLAN.md](PROJECT_PLAN.md) for the analysis contract, assumptions, and future scope.

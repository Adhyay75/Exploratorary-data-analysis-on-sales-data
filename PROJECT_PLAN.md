# Reusable Sales EDA Project Plan

## Goal

Build a reusable Python application that accepts a user's sales CSV or Excel workbook, helps map varied column names, and produces clear exploratory summaries and visual reports without requiring a fixed dataset schema.

## Recommended approach

Use Streamlit for the upload-and-analysis experience, with Pandas for ingestion and transformation, NumPy for descriptive statistics, and Matplotlib for charts. A notebook is useful for one dataset at a time but gives every user a manual setup burden; a command-line tool accepts files but is less approachable for mapping unknown schemas and inspecting reports. The interactive app is the best fit for the requested reusable upload workflow.

## Who it serves and success criteria

- A learner, analyst, or small business user with a CSV or XLSX sales export.
- The user can upload a file, choose an Excel worksheet, confirm suggested column mappings, and get a report even when optional fields are absent.
- Core metrics never silently claim more precision than the uploaded data supports. If there is no order ID, row count is presented as a transaction proxy. If there is no revenue column, revenue can be derived from quantity times unit price when both exist.
- The user can download a cleaned dataset and a concise Markdown findings report.

## Scope

### Included

- CSV, TSV, XLSX, and XLS uploads, workbook sheet selection, data preview, and flexible column mapping.
- Data-quality checks for empty rows, missing cells, exact duplicates, date parsing, and numeric parsing; fully empty rows are excluded and exact duplicate removal is optional.
- Common metrics: revenue, order count or row proxy, units, average order value, period-over-period changes, and row-level sales mean/median/standard deviation.
- Optional metrics when the mapped fields exist: gross profit/margin from unit cost, discount totals, and return rate.
- Monthly revenue/order/unit trends, month-of-year seasonality, category and regional summaries, top products, and revenue concentration.
- Matplotlib charts for segment summaries and an interactive Plotly revenue trend with clear labels, Indian currency formatting, hover values, and optional user-defined event annotations.
- Downloadable cleaned CSV and Markdown report; a generic sample dataset for trying the app.
- Run instructions, input assumptions, and a reusable analysis plan.

### Not included

- Database connections, automatic cloud uploads, forecasting, causal claims, or business recommendations unsupported by the input.
- Automatic classification of every proprietary sales schema. Suggestions are editable and user mapping remains authoritative.
- Hard-coded COVID lockdown or vaccine dates. Dates differ by country, state, and business; users can add context-specific markers.
- Currency conversion or inference. The app defaults to INR display; users can select another display currency, but values are not converted.

## Data contract and analysis rules

The app supports line-item or order-level exports. It recognizes common aliases for date, revenue/sales, quantity, unit price, order ID, product, category, region, customer, unit cost, discount, and return status. The user can override each suggestion.

- Revenue uses a mapped sales/revenue/amount field when available. Otherwise it is derived as quantity × unit price. If neither source is available, the app explains which revenue-based analyses cannot be calculated.
- Order count uses distinct mapped order IDs. Without an order ID, it uses valid input rows and labels the measure as a row-based proxy.
- Average order value is revenue divided by the order measure and carries the same proxy qualification when applicable.
- Unit cost is multiplied by quantity to estimate cost when both are available; when quantity is absent, unit cost is treated as a row-level cost proxy. Gross profit and margin are omitted when cost is missing.
- Discounts are reported as supplied and are not subtracted from revenue because exports differ on whether sales are already net of discounts.
- Return rate is calculated only when a mapped return-status field can be interpreted. Ambiguous values remain unmapped until the user chooses a field.
- Invalid dates and numeric values are reported. Missing dimensions are grouped under “Unspecified” in breakdowns; invalid dates are excluded from time-based views, not from overall metrics.
- Month-of-year seasonality aggregates values across years, and is shown only with at least two distinct years of valid data.
- Event annotations are optional, user-entered date and label pairs; event proximity is descriptive and is not presented as causal impact.

## Architecture

- `app.py`: Streamlit upload flow, sidebar mapping and filters, dashboard layout, downloads.
- `sales_eda/io.py`: read delimited text and Excel data and provide generic sample data.
- `sales_eda/schema.py`: aliases, suggested mappings, parsing, and quality report.
- `sales_eda/analysis.py`: KPIs and reusable time/dimension summaries.
- `sales_eda/charts.py`: Matplotlib and Plotly chart builders.
- `sales_eda/report.py`: findings text and downloadable report serialization.
- `README.md`, `requirements.txt`, `.gitignore`: setup and project metadata.

## Build sequence

1. Create the application skeleton, dependencies, and user-facing run guide.
2. Implement file ingestion, schema suggestions, normalization, and quality diagnostics.
3. Implement reusable metrics and optional-field analyses with clear proxy labels.
4. Build chart and Markdown report functions, including optional event markers.
5. Assemble the Streamlit upload, mapping, filtering, dashboard, and download flow.
6. Review the source and documentation for consistency with the data contract.

## Calls made for implementation

- Streamlit is the app framework because the central workflow is file upload, field mapping, and reviewing results.
- Core analysis runs in the Streamlit process selected by the user and does not save uploaded files.
- INR is the default display currency, with Indian digit grouping; currency selection changes labels only and does not convert values.
- An optional sample file is generated in memory so the app does not depend on a fixed example file.

## Known limits

- Excel macro-enabled workbooks are outside the first version; `.xlsx` and `.xls` data sheets are supported.
- Automatic date and number parsing can be ambiguous for locale-specific formats; users should review the detected mapping and quality notes.
- A simple row-level return flag does not calculate returned units or net revenue unless the source export already represents those values.

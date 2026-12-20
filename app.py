"""Streamlit dashboard for exploratory analysis of varied sales files."""

from __future__ import annotations

from io import BytesIO

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from sales_eda.analysis import (
    dimension_summary,
    event_rows,
    kpi_summary,
    period_change,
    seasonality_summary,
    time_summary,
)
from sales_eda.charts import dimension_chart, interactive_trend_chart, mix_chart, seasonality_chart
from sales_eda.io import excel_sheet_names, read_csv_file, read_excel_file, sample_sales_data
from sales_eda.report import (
    CURRENCY_LABELS,
    CURRENCY_OPTIONS,
    DEFAULT_CURRENCY,
    csv_bytes,
    currency_symbol,
    findings_markdown,
    format_currency,
)
from sales_eda.schema import ROLES, normalize_sales_data, suggest_mapping

st.set_page_config(page_title="Sales Signals | EDA", page_icon="◒", layout="wide")
st.markdown("""
<style>
:root { --ink:#172a24; --green:#20735c; --muted:#65736c; --line:#e4e9e4; --paper:#f7f8f5; }
html, body, [class*="css"] { font-family:ui-sans-serif,system-ui,-apple-system,sans-serif; color:var(--ink); }
.stApp { background:var(--paper); }
[data-testid="stSidebar"] { background:#eef2ed; border-right:1px solid var(--line); }
h1,h2,h3 { font-family:ui-sans-serif,system-ui,-apple-system,sans-serif !important; letter-spacing:-.035em; color:var(--ink); }
.hero { padding:1.4rem 0 .8rem; }
.eyebrow { color:var(--green); font-size:.74rem; font-weight:700; text-transform:uppercase; letter-spacing:.13em; }
.hero h1 { margin:.25rem 0 .2rem; font-size:2.15rem; }
.hero p { color:var(--muted); font-size:1rem; max-width:48rem; }
[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); padding:1rem 1.1rem; border-radius:14px; box-shadow:0 3px 12px rgba(23,42,36,.035); }
[data-testid="stMetricLabel"] { color:var(--muted); font-size:.82rem; }
[data-testid="stMetricValue"] { color:var(--ink); font-family:'Manrope',sans-serif; font-size:1.5rem; }
.section-head { margin:1.3rem 0 .2rem; }
div[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; border-color:var(--line); border-radius:16px; }
.small-note { font-size:.83rem; color:var(--muted); }
button[kind="primary"] { background:var(--green); border-color:var(--green); }
</style>
""", unsafe_allow_html=True)


def money(value: float | int | None, currency: str) -> str:
    return "—" if value is None or pd.isna(value) else format_currency(value, currency, decimal_places=0)


def render_fig(fig: plt.Figure) -> None:
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)


st.sidebar.markdown("### SALES SIGNALS")
st.sidebar.caption("Exploratory analysis for your sales exports")
uploaded = st.sidebar.file_uploader("Upload a sales file", type=["csv", "tsv", "xlsx", "xls"], help="Files are processed by the Streamlit app you run; the app does not save uploads.")
use_sample = st.sidebar.button("Explore a sample dataset", use_container_width=True)
if use_sample:
    st.session_state["use_sample_data"] = True

raw: pd.DataFrame | None = None
source_name = ""
if uploaded is not None:
    st.session_state["use_sample_data"] = False
    source_name = uploaded.name
    try:
        if uploaded.name.lower().endswith((".xlsx", ".xls")):
            engine = "openpyxl" if uploaded.name.lower().endswith(".xlsx") else "xlrd"
            workbook = BytesIO(uploaded.getvalue())
            sheets = excel_sheet_names(workbook, engine)
            chosen_sheet = st.sidebar.selectbox("Worksheet", sheets, index=0)
            raw = read_excel_file(BytesIO(uploaded.getvalue()), chosen_sheet, engine)
        else:
            raw = read_csv_file(BytesIO(uploaded.getvalue()))
    except Exception as exc:
        st.error(f"I couldn't read this file: {exc}")
        st.stop()
elif st.session_state.get("use_sample_data", False):
    raw = sample_sales_data()
    source_name = "Sample sales data"

st.markdown("""
<div class="hero">
  <div class="eyebrow">Sales data, made legible</div>
  <h1>Find the signal in your sales.</h1>
  <p>Upload a CSV or Excel export. Confirm the fields, then explore performance, seasonality, and data quality in one place.</p>
</div>
""", unsafe_allow_html=True)

if raw is None:
    left, right = st.columns([1.1, .9], gap="large")
    with left:
        st.markdown("#### Start with any sales export")
        st.write("Sales Signals adapts to the columns in your file. It suggests field matches, explains missing inputs, and only shows optional metrics when the data supports them.")
        st.markdown("**Works with**  ·  CSV / TSV  ·  Excel `.xlsx` / `.xls`  ·  order-level or line-item data")
        st.info("Uploads are processed by the Streamlit app you run and are not saved by this project. Try the sample dataset from the sidebar to preview the report.")
    with right:
        st.markdown("#### What you’ll get")
        st.markdown("- Revenue and order trends\n- Product, category, and regional leaders\n- Month-of-year seasonality (with enough history)\n- Quality checks and downloadable findings")
    st.stop()

if raw.empty or not len(raw.columns):
    st.warning("This file has no data rows or columns to analyze.")
    st.stop()

st.caption(f"**{source_name}**  ·  {len(raw):,} rows  ·  {len(raw.columns):,} columns")
with st.expander("Preview uploaded data", expanded=False):
    st.dataframe(raw.head(12), use_container_width=True, hide_index=True)

suggested = suggest_mapping(list(raw.columns))
st.sidebar.markdown("---")
st.sidebar.markdown("### Match your fields")
st.sidebar.caption("Suggestions are editable. At minimum, map revenue or quantity + unit price.")
mapping: dict[str, str | None] = {}
for role, label in ROLES.items():
    options: list[str | None] = [None, *[str(c) for c in raw.columns]]
    guess = suggested.get(role)
    index = options.index(guess) if guess in options else 0
    selected = st.sidebar.selectbox(label, options, index=index, key=f"field_{role}", format_func=lambda value: "Not mapped" if value is None else value)
    mapping[role] = selected
remove_duplicates = st.sidebar.checkbox("Remove exact duplicate rows", value=False, help="The report will count exact duplicates even when this is off.")
currency = st.sidebar.selectbox(
    "Display currency label", CURRENCY_OPTIONS, index=CURRENCY_OPTIONS.index(DEFAULT_CURRENCY),
    format_func=lambda code: CURRENCY_LABELS.get(code, code),
)
if currency == "Other":
    currency = st.sidebar.text_input("Currency label", value="CUR")[:8] or "CUR"

data, quality = normalize_sales_data(raw, mapping, remove_duplicates=remove_duplicates)
if "revenue" not in data or not data["revenue"].notna().any():
    st.warning("Revenue-based analysis needs a mapped sales/revenue column, or both quantity and unit price. Use the field selectors in the sidebar to continue.")
    with st.expander("What I found in your columns"):
        st.write("Available columns:", ", ".join(map(str, raw.columns)))
    st.stop()

valid_dates = data["date"].dropna() if "date" in data else pd.Series(dtype="datetime64[ns]")
filtered = data.copy()
if not valid_dates.empty:
    start, end = valid_dates.min().date(), valid_dates.max().date()
    selected_range = st.sidebar.date_input("Date range", value=(start, end), min_value=start, max_value=end)
    if isinstance(selected_range, tuple) and len(selected_range) == 2:
        start_date, end_date = pd.Timestamp(selected_range[0]), pd.Timestamp(selected_range[1])
        filtered = filtered.loc[filtered["date"].between(start_date, end_date + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)) | filtered["date"].isna()]
events_text = st.sidebar.text_input("Timeline event markers (optional)", placeholder="2020-03-11: Event name; 2021-01-01: Second event")
events = event_rows(events_text)

metrics = kpi_summary(filtered)
monthly = time_summary(filtered, "month")
seasonal = seasonality_summary(filtered)
change = period_change(filtered)
report = findings_markdown(filtered, metrics, quality, str(currency), change)

st.markdown(f"#### Overview <span class='small-note'>· {len(filtered):,} rows in selected date range</span>", unsafe_allow_html=True)
kpi_cols = st.columns(5 if metrics.get("gross_profit") is not None else 4)
kpi_cols[0].metric("Revenue", money(metrics.get("revenue"), str(currency)), f"{change:+.1f}% vs prior month" if change is not None else None)
kpi_cols[1].metric("Orders", f"{metrics['orders']:,}", help=str(metrics["order_basis"]))
kpi_cols[2].metric("Avg. order value", money(metrics.get("average_order_value"), str(currency)))
kpi_cols[3].metric("Units", f"{metrics['units']:,.0f}" if metrics.get("units") is not None else "—")
if metrics.get("gross_profit") is not None:
    margin = metrics.get("gross_margin_percent")
    kpi_cols[4].metric("Gross margin", f"{margin:.1f}%" if margin is not None else "—")
if metrics.get("order_basis") == "rows (order proxy)":
    st.caption("Order IDs were not mapped, so the order count and average order value use rows as proxies.")

st.markdown("#### Revenue trend")
st.plotly_chart(
    interactive_trend_chart(monthly, str(currency), events),
    use_container_width=True,
    theme=None,
    key="revenue-trend",
)
if events:
    st.caption("Event markers are visual context only; they do not imply that an event caused a sales change.")

st.markdown("#### What’s driving sales")
selected_dims = [(role, label) for role, label in (("product", "Product"), ("category", "Category"), ("region", "Region")) if role in filtered and filtered[role].notna().any()]
if selected_dims:
    for start_index in range(0, len(selected_dims), 2):
        group = selected_dims[start_index:start_index + 2]
        dim_cols = st.columns(len(group), gap="large")
        for col, (role, label) in zip(dim_cols, group):
            with col:
                summary = dimension_summary(filtered, role)
                render_fig(dimension_chart(summary, role, str(currency), f"Revenue by {label.lower()}"))
                st.dataframe(summary.rename(columns={role: label, "revenue": f"Revenue ({currency_symbol(str(currency))})", "rows": "Rows", "mean": "Mean sale", "median": "Median sale", "std": "Std. dev.", "revenue_share_percent": "Revenue share %"}), use_container_width=True, hide_index=True)
    mix_role, mix_label = next(((role, label) for role, label in selected_dims if role in ("product", "category")), selected_dims[0])
    st.markdown(f"**Sales mix · {mix_label.lower()}**")
    render_fig(mix_chart(dimension_summary(filtered, mix_role), mix_role))
else:
    st.info("Map a product, category, or region field to unlock sales breakdowns.")

st.markdown("#### Seasonality")
season_cols = st.columns([1.1, .9], gap="large")
with season_cols[0]:
    render_fig(seasonality_chart(seasonal, str(currency)))
with season_cols[1]:
    if not seasonal.empty:
        best = seasonal.loc[seasonal["average_revenue"].idxmax()]
        quiet = seasonal.loc[seasonal["average_revenue"].idxmin()]
        st.markdown("**Across the years in this file**")
        st.write(f"The strongest average month is **{pd.Timestamp(2000, int(best['calendar_month']), 1).strftime('%B')}** at {money(best['average_revenue'], str(currency))}.")
        st.write(f"The quietest average month is **{pd.Timestamp(2000, int(quiet['calendar_month']), 1).strftime('%B')}** at {money(quiet['average_revenue'], str(currency))}.")
        st.caption(f"Seasonality compares {int(seasonal['years_observed'].max())} years where available. It is descriptive, not a forecast.")
    else:
        st.info("Seasonality appears after at least two distinct years of dated sales are available.")

st.markdown("#### Data quality")
quality_metrics = [
    ("Exact duplicates", quality["exact_duplicate_rows"], None),
    ("Missing cells", quality["missing_cells"], f"{quality['missing_percent']:.1f}% of cells"),
    ("Invalid dates", quality["invalid_dates"], None),
    ("Invalid revenue rows", quality["invalid_revenue"], None),
    ("Negative revenue rows", quality["negative_revenue_rows"], None),
    ("Fully blank rows", quality["blank_rows"], None),
]
if "unrecognized_return_flags" in quality:
    quality_metrics.append(("Unclear return flags", quality["unrecognized_return_flags"], None))
for start_index in range(0, len(quality_metrics), 4):
    group = quality_metrics[start_index:start_index + 4]
    quality_columns = st.columns(len(group))
    for column, (label, value, detail) in zip(quality_columns, group):
        column.metric(label, f"{value:,}", help=detail)
if quality["exact_duplicate_rows"] and not remove_duplicates:
    st.caption("Exact duplicates are still included. Turn on “Remove exact duplicate rows” in the sidebar to exclude them from this analysis.")
if metrics.get("discount_total") is not None:
    st.caption(f"Recorded discounts total {money(metrics['discount_total'], str(currency))}; they are shown separately because source exports may already report net sales.")

with st.expander("Monthly summary table"):
    if monthly.empty:
        st.write("Map a valid date column to see the monthly table.")
    else:
        st.dataframe(monthly.rename(columns={"period": "Month", "revenue": f"Revenue ({currency_symbol(str(currency))})", "quantity": "Units", "orders": "Orders", "orders_proxy": "Rows (order proxy)"}), use_container_width=True, hide_index=True)

st.markdown("#### Take the findings with you")
download_a, download_b = st.columns([1, 1])
with download_a:
    st.download_button("Download findings report", report, file_name="sales-eda-report.md", mime="text/markdown", type="primary")
with download_b:
    st.download_button("Download cleaned analysis data", csv_bytes(filtered), file_name="sales-eda-cleaned.csv", mime="text/csv")
st.caption("The cleaned export contains the mapped canonical fields and derived metrics used in this report.")

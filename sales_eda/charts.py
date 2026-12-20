"""Accessible Matplotlib charts for the sales dashboard."""

from __future__ import annotations

from collections.abc import Iterable

import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go

from sales_eda.report import currency_symbol, format_currency

INK = "#172a24"
GREEN = "#20735c"
MINT = "#b9dccf"
ORANGE = "#d17e45"
GRID = "#e5e9e4"


def _style(ax: plt.Axes) -> None:
    ax.set_facecolor("#ffffff")
    ax.grid(axis="y", color=GRID, linewidth=.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors="#5e6b64", labelsize=9)
    ax.title.set_color(INK)
    ax.xaxis.label.set_color("#5e6b64")
    ax.yaxis.label.set_color("#5e6b64")


def interactive_trend_chart(
    summary: pd.DataFrame,
    currency: str,
    events: Iterable[tuple[pd.Timestamp, str]] = (),
) -> go.Figure:
    """Create a monthly line chart with revenue and signed change on hover."""
    fig = go.Figure()
    if summary.empty:
        fig.add_annotation(text="Map a date and revenue field to see the trend.", showarrow=False)
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
        return fig

    monthly_revenue = summary["revenue"].astype(float).tolist()
    hover_values: list[list[str]] = []
    for index, revenue in enumerate(monthly_revenue):
        if index == 0:
            change_amount, change_percent = "No previous month", "—"
        else:
            delta = revenue - monthly_revenue[index - 1]
            change_amount = f"+{format_currency(delta, currency, 0)}" if delta >= 0 else format_currency(delta, currency, 0)
            previous = monthly_revenue[index - 1]
            change_percent = f"{delta / abs(previous) * 100:+.1f}%" if previous else "— (previous month was 0)"
        hover_values.append([
            format_currency(revenue, currency, 0),
            change_amount,
            change_percent,
        ])

    fig.add_trace(go.Scatter(
        x=summary["period"],
        y=monthly_revenue,
        mode="lines+markers",
        name="Revenue",
        line={"color": GREEN, "width": 3},
        marker={"color": GREEN, "size": 9, "line": {"color": "#ffffff", "width": 2}},
        fill="tozeroy",
        fillcolor="rgba(185, 220, 207, 0.32)",
        customdata=hover_values,
        hovertemplate=(
            "<b>Month: %{x|%B %Y}</b><br>"
            "Revenue: %{customdata[0]}<br>"
            "Change vs previous month: %{customdata[1]}<br>"
            "Change: %{customdata[2]}<extra></extra>"
        ),
    ))
    for date, label in events:
        if summary["period"].min() <= date <= summary["period"].max():
            fig.add_vline(x=date, line_color=ORANGE, line_width=1.2, line_dash="dash")
            fig.add_annotation(
                x=date, y=1, yref="paper", text=label, textangle=-90,
                showarrow=False, xshift=8, yshift=-4, font={"size": 10, "color": ORANGE},
            )
    fig.update_layout(
        title={"text": "Revenue over time", "x": 0, "xanchor": "left"},
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#ffffff",
        hovermode="closest",
        margin={"l": 12, "r": 18, "t": 48, "b": 8},
        font={"family": "ui-sans-serif, system-ui, sans-serif", "color": INK},
        showlegend=False,
    )
    fig.update_xaxes(title_text="", tickformat="%b\n%Y", gridcolor=GRID, linecolor=GRID, showline=True)
    fig.update_yaxes(
        title_text=f"Revenue ({currency_symbol(currency)})",
        gridcolor=GRID,
        zeroline=True,
        zerolinecolor="#aebbb3",
        zerolinewidth=1.3,
    )
    return fig


def dimension_chart(summary: pd.DataFrame, dimension: str, currency: str, title: str | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(7, 3.5), layout="constrained")
    if summary.empty:
        ax.text(.5, .5, f"Map {dimension} and revenue to see this breakdown.", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        return fig
    labels = summary[dimension].astype(str)
    bars = ax.barh(labels.iloc[::-1], summary["revenue"].iloc[::-1], color=GREEN)
    ax.bar_label(bars, labels=[f"{value:,.0f}" for value in summary["revenue"].iloc[::-1]], padding=4, fontsize=8, color=INK)
    ax.set_title(title or f"Revenue by {dimension.replace('_', ' ')}", loc="left", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel(f"Revenue ({currency_symbol(currency)})")
    ax.set_ylabel("")
    ax.margins(x=.18)
    _style(ax)
    return fig


def seasonality_chart(summary: pd.DataFrame, currency: str) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(7, 3.5), layout="constrained")
    if summary.empty:
        ax.text(.5, .5, "At least two years of dated sales are needed for seasonality.", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        return fig
    labels = [pd.Timestamp(2000, int(month), 1).strftime("%b") for month in summary["calendar_month"]]
    ax.bar(labels, summary["average_revenue"], color=MINT, edgecolor=GREEN, linewidth=.7)
    ax.plot(labels, summary["average_revenue"], color=GREEN, linewidth=1.8, marker="o", markersize=4)
    ax.set_title("Average revenue by month of year", loc="left", fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel(f"Average revenue ({currency_symbol(currency)})")
    _style(ax)
    return fig


def mix_chart(summary: pd.DataFrame, dimension: str) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(6, 3.5), layout="constrained")
    if summary.empty:
        ax.text(.5, .5, "Map a dimension and revenue field to see sales mix.", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        return fig
    top = summary.head(5).copy()
    top = top.loc[top["revenue"] > 0]
    if top.empty:
        ax.text(.5, .5, "No positive revenue values are available for a mix chart.", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        return fig
    colors = [GREEN, "#4a967c", "#82b69f", "#afcfbf", "#d7e6dc"]
    ax.pie(top["revenue"].clip(lower=0), labels=top[dimension].astype(str), autopct="%1.0f%%",
           startangle=90, colors=colors[:len(top)], textprops={"fontsize": 8, "color": INK},
           wedgeprops={"linewidth": 1, "edgecolor": "white"})
    ax.set_title(f"Top {len(top)} {dimension.replace('_', ' ')} mix", loc="left", fontsize=13, fontweight="bold", pad=12)
    return fig

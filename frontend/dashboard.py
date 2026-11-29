"""Summarize and visualize real inference responses."""

import math
from collections import Counter
from statistics import mean

import plotly.graph_objects as go
import streamlit as st

from workload import MODEL_LABELS, STRATEGY_LABELS, WORKLOAD_LABELS

MODEL_COLORS = {"model-a": "#5CA9FF", "model-b": "#BB91FA"}
SUCCESS = "#4ED6A7"
FAILURE = "#FF758B"
HISTORY_LIMIT = 100


def show_metrics(run):
    successful = [record for record in run.records if record.error is None]
    latencies = sorted(record.latency_ms for record in successful)
    completed = len(run.records)
    succeeded = len(successful)
    p95 = latencies[math.ceil(0.95 * succeeded) - 1] if succeeded else None

    st.subheader("Performance overview")
    counts = (
        ("Total requests", run.sent),
        ("Successful requests", succeeded),
        ("Failed requests", completed - succeeded),
        ("Active requests", run.active),
    )
    performance = (
        ("Average latency", f"{mean(latencies):,.1f} ms" if latencies else "—"),
        ("P95 latency", f"{p95:,.1f} ms" if p95 is not None else "—"),
        ("Throughput", f"{succeeded / run.elapsed:.2f} req/s" if run.elapsed else "—"),
        ("Success rate", f"{succeeded / completed:.1%}" if completed else "—"),
    )

    for row in (counts, performance):
        for column, (label, value) in zip(st.columns(4), row):
            column.metric(label, value, border=True)


def show_chart(figure, title, run_key, x_title=None, y_title=None):
    with st.container(border=True):
        st.markdown(f"**{title}**")
        figure.update_layout(
            template="plotly_dark",
            font=dict(family="Inter, sans-serif", color="#C8D2E2"),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=230,
            margin=dict(l=8, r=8, t=8, b=8),
            xaxis_title=x_title,
            yaxis_title=y_title,
            legend=dict(orientation="h", y=-0.35),
            uirevision=run_key,
        )
        figure.update_xaxes(gridcolor="#253249", zeroline=False)
        figure.update_yaxes(gridcolor="#253249", zeroline=False, rangemode="tozero")
        st.plotly_chart(
            figure, theme=None, config={"displaylogo": False}, key=title
        )


def show_charts(run):
    st.subheader("Performance charts")
    if not run.records:
        st.caption("Charts appear after the first request finishes.")
        return

    succeeded = Counter()
    failed = Counter()
    models = {model: [] for model in MODEL_LABELS}
    for record in run.records:
        bucket = int(record.completed_at)
        if record.error is None:
            succeeded[bucket] += 1
            models.setdefault(record.model, []).append(record)
        else:
            failed[bucket] += 1

    seconds = list(range(math.floor(run.elapsed) + 1))
    success_counts = [succeeded[second] for second in seconds]
    failure_counts = [failed[second] for second in seconds]
    run_key = run.records[0].timestamp.isoformat()

    latency = go.Figure()
    distribution = go.Figure()
    averages = go.Figure()
    for model, records in models.items():
        label = MODEL_LABELS.get(model, model)
        color = MODEL_COLORS.get(model, "#A3AEC0")
        if records:
            latency.add_scatter(
                name=label,
                x=[round(record.completed_at, 3) for record in records],
                y=[record.latency_ms for record in records],
                mode="lines+markers",
                line=dict(color=color, width=2),
                marker=dict(size=5),
            )
            averages.add_bar(
                x=[label], y=[mean(record.latency_ms for record in records)],
                marker_color=color, showlegend=False,
            )
        distribution.add_bar(
            x=[label], y=[len(records)], marker_color=color, showlegend=False
        )

    rate = go.Figure(go.Scatter(
        x=seconds, y=success_counts, mode="lines", line=dict(color=SUCCESS, shape="hv"),
        fill="tozeroy", fillcolor="rgba(78, 214, 167, 0.15)",
    ))
    outcomes = go.Figure([
        go.Bar(name="Successful", x=seconds, y=success_counts, marker_color=SUCCESS),
        go.Bar(name="Failed", x=seconds, y=failure_counts, marker_color=FAILURE),
    ]).update_layout(barmode="stack")

    left, right = st.columns(2)
    with left:
        if latency.data:
            show_chart(latency, "Request latency", run_key, "Elapsed time (s)", "Latency (ms)")
        else:
            st.info("Latency becomes available after a successful request.")
    with right:
        show_chart(rate, "Throughput", run_key, "Elapsed time (s)", "Successful req/s")

    left, right = st.columns(2)
    with left:
        show_chart(outcomes, "Request outcomes", run_key, "Elapsed time (s)", "Requests")
    with right:
        show_chart(distribution, "Model distribution", run_key, y_title="Successful requests")
    if averages.data:
        show_chart(averages, "Average latency by model", run_key, y_title="Latency (ms)")


def show_history(run):
    st.subheader("Request history")
    if not run.records:
        st.caption("Recent requests appear here as they finish.")
        return

    st.caption("Last 100 completed requests · timestamps in UTC")
    rows = [
        {
            "Request ID": record.request_id,
            "Timestamp": record.timestamp.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
            "Workload": WORKLOAD_LABELS[run.config.workload_type],
            "Routing": STRATEGY_LABELS[run.config.routing_strategy],
            "Selected model": MODEL_LABELS.get(record.model, record.model),
            "Hostname": record.hostname,
            "Computation (ms)": record.computation_ms,
            "Total (ms)": record.latency_ms,
            "Status": f"Failed · {record.error}" if record.error else "Successful",
        }
        for record in reversed(run.records[-HISTORY_LIMIT:])
    ]
    st.dataframe(
        rows, hide_index=True, width="stretch", height=320,
        column_config={
            "Computation (ms)": st.column_config.NumberColumn(format="%.2f"),
            "Total (ms)": st.column_config.NumberColumn(format="%.2f"),
        },
    )


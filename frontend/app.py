"""Render the ModelRoute dashboard and manage one workload per session."""

import httpx
import streamlit as st

from dashboard import show_charts, show_history, show_metrics
from workload import (
    MODEL_LABELS,
    ROUTER_URL,
    STRATEGY_LABELS,
    WORKLOAD_LABELS,
    WorkloadConfig,
    WorkloadRun,
)


@st.fragment(run_every=5)
def show_service_health():
    try:
        response = httpx.get(f"{ROUTER_URL}/health/services", timeout=3.0)
        response.raise_for_status()
        health = response.json()
    except (httpx.HTTPError, ValueError):
        health = {}

    models = health.get("models", {}) if isinstance(health, dict) else {}
    router_status = health.get("status") if isinstance(health, dict) else None
    statuses = {
        "Inference router": router_status,
        **{
            label: models.get(model) if isinstance(models, dict) else None
            for model, label in MODEL_LABELS.items()
        },
    }
    for column, (label, status) in zip(st.columns(len(statuses)), statuses.items()):
        column.metric(label, "Healthy" if status == "healthy" else "Unavailable")


def show_workload(run):
    refresh_while_busy = run.snapshot().busy

    @st.fragment(run_every=1 if refresh_while_busy else None)
    def render():
        snapshot = run.snapshot()
        if refresh_while_busy and not snapshot.busy:
            st.rerun()

        st.subheader("Workload controls")
        profile_column, strategy_column = st.columns(2)
        workload_type = profile_column.selectbox(
            "Workload", tuple(WORKLOAD_LABELS), format_func=WORKLOAD_LABELS.__getitem__,
            disabled=snapshot.busy,
        )
        routing_strategy = strategy_column.selectbox(
            "Routing strategy", tuple(STRATEGY_LABELS),
            format_func=STRATEGY_LABELS.__getitem__, disabled=snapshot.busy,
        )
        rate_column, duration_column, concurrency_column = st.columns(3)
        rate = rate_column.slider("Requests per second", 1, 10, 5, disabled=snapshot.busy)
        duration = duration_column.slider("Duration (seconds)", 10, 300, 30, disabled=snapshot.busy)
        concurrency = concurrency_column.slider("Max concurrent requests", 1, 20, 5, disabled=snapshot.busy)

        start, stop, reset = st.columns(3)
        if start.button("Start workload", type="primary", disabled=snapshot.busy):
            run.start(WorkloadConfig(workload_type, routing_strategy, rate, duration, concurrency))
            st.rerun()
        if stop.button("Stop workload", disabled=snapshot.phase != "Running"):
            run.stop()
            st.rerun()
        if reset.button("Reset results", disabled=snapshot.busy or snapshot.config is None):
            run.reset()
            st.rerun()

        st.write(f"**{snapshot.phase}** · {snapshot.elapsed:.1f} s elapsed")
        if snapshot.phase == "Run failed":
            st.error("The workload stopped unexpectedly. Check the frontend logs for details.")

        show_metrics(snapshot)
        show_charts(snapshot)
        show_history(snapshot)

    render()


def main():
    st.set_page_config(page_title="ModelRoute", layout="wide")
    if "workload_run" not in st.session_state:
        st.session_state.workload_run = WorkloadRun()

    st.title("ModelRoute")
    show_service_health()
    show_workload(st.session_state.workload_run)


if __name__ == "__main__":
    main()

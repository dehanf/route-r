"""Run one bounded, staggered inference workload per dashboard session."""

import asyncio
import logging
import os
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx

logger = logging.getLogger(__name__)

ROUTER_URL = os.getenv("ROUTER_URL", "http://localhost:8002").rstrip("/")
MODEL_LABELS = {"model-a": "Model A", "model-b": "Model B"}
WORKLOAD_LABELS = {"small": "Small", "medium": "Medium", "large": "Large"}
STRATEGY_LABELS = {
    "round-robin": "Round Robin",
    "least-connections": "Least Connections",
}


@dataclass(frozen=True)
class WorkloadConfig:
    workload_type: str
    routing_strategy: str
    rate: int
    duration: int
    concurrency: int


@dataclass(frozen=True)
class RequestRecord:
    request_id: int
    timestamp: datetime
    completed_at: float
    model: str | None = None
    hostname: str | None = None
    computation_ms: float | None = None
    latency_ms: float | None = None
    error: str | None = None


@dataclass(frozen=True)
class RunSnapshot:
    config: WorkloadConfig | None
    phase: str
    elapsed: float
    sent: int
    records: tuple[RequestRecord, ...]

    @property
    def active(self):
        return self.sent - len(self.records)

    @property
    def busy(self):
        return self.phase in {"Running", "Draining"}


class WorkloadRun:
    """Own mutable run data behind a lock and expose immutable snapshots."""

    def __init__(self, router_url=ROUTER_URL):
        self._router_url = router_url
        self._lock = threading.Lock()
        self._clear()

    def _clear(self):
        self._config = None
        self._phase = "Ready"
        self._start = None
        self._end = None
        self._sent = 0
        self._records = []

    def snapshot(self):
        with self._lock:
            elapsed = 0.0
            if self._start is not None:
                end = self._end if self._end is not None else time.monotonic()
                elapsed = end - self._start
            return RunSnapshot(
                self._config, self._phase, elapsed, self._sent, tuple(self._records)
            )

    def start(self, config):
        if not (
            config.workload_type in WORKLOAD_LABELS
            and config.routing_strategy in STRATEGY_LABELS
            and 1 <= config.rate <= 10
            and 10 <= config.duration <= 300
            and 1 <= config.concurrency <= 20
        ):
            raise ValueError("Invalid workload configuration")

        with self._lock:
            if self._phase in {"Running", "Draining"}:
                return
            self._clear()
            self._config = config
            self._start = time.monotonic()
            self._phase = "Running"
            try:
                threading.Thread(target=self._run, args=(config,), daemon=True).start()
            except RuntimeError:
                logger.exception("Could not start the workload thread")
                self._phase = "Run failed"
                self._end = time.monotonic()

    def stop(self):
        with self._lock:
            if self._phase == "Running":
                self._phase = "Draining"

    def reset(self):
        with self._lock:
            if self._phase not in {"Running", "Draining"}:
                self._clear()

    def _run(self, config):
        try:
            asyncio.run(self._generate(config))
        except Exception:
            logger.exception("Background workload failed")
            with self._lock:
                self._phase = "Run failed"
                self._end = time.monotonic()
        else:
            with self._lock:
                self._phase = "Complete"
                self._end = time.monotonic()

    async def _generate(self, config):
        interval = 1 / config.rate
        deadline = self._start + config.duration
        tasks = set()
        timeout = httpx.Timeout(65.0, connect=5.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            # Skip a tick at capacity. A skipped request never enters a backlog.
            for _ in range(config.duration * config.rate):
                with self._lock:
                    remaining = deadline - time.monotonic()
                    if self._phase != "Running" or remaining <= 0:
                        break
                    if self._sent - len(self._records) < config.concurrency:
                        self._sent += 1
                        task = asyncio.create_task(
                            self._request(client, config, self._sent)
                        )
                        tasks.add(task)
                        task.add_done_callback(tasks.discard)
                await asyncio.sleep(min(interval, remaining))

            with self._lock:
                self._phase = "Draining"
            await asyncio.gather(*tasks)

    async def _request(self, client, config, request_id):
        timestamp = datetime.now(timezone.utc)
        fields = {}
        try:
            response = await client.post(
                f"{self._router_url}/inference",
                json={
                    "workload_type": config.workload_type,
                    "routing_strategy": config.routing_strategy,
                },
            )
            response.raise_for_status()
            data = response.json()
            result = data["result"]
            fields = {
                "model": str(data["selected_server"]),
                "hostname": str(result["hostname"]),
                "computation_ms": float(result["latency_ms"]),
                "latency_ms": float(data["total_latency_ms"]),
            }
        except httpx.HTTPStatusError as exc:
            fields = {"error": f"HTTP {exc.response.status_code}"}
        except httpx.TimeoutException:
            fields = {"error": "Router request timed out"}
        except httpx.RequestError:
            fields = {"error": "Router unavailable"}
        except (ValueError, KeyError, TypeError):
            fields = {"error": "Invalid router response"}

        record = RequestRecord(
            request_id, timestamp, time.monotonic() - self._start, **fields
        )
        with self._lock:
            self._records.append(record)


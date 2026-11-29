import asyncio
import httpx
import time
import os
from metrics import calculate_metrics


ROUTER_URL = os.getenv(
    "ROUTER_URL",
    "http://localhost:8002"
)

async def send_request(client, workload_type, routing_strategy):

    response = await client.post(
        f"{ROUTER_URL}/inference",
        json={
            "workload_type": workload_type,
            "routing_strategy": routing_strategy
        }
    )

    response.raise_for_status()

    return response.json()


async def generate_workload(
    num_requests,
    workload_type,
    routing_strategy,
    requests_per_second
):
    interval = 1 / requests_per_second

    async with httpx.AsyncClient(timeout=60.0) as client:

        tasks = []

        for i in range(num_requests):

            task = asyncio.create_task(
                send_request(
                    client,
                    workload_type,
                    routing_strategy
                )
            )

            tasks.append(task)

            if i < num_requests - 1:
                await asyncio.sleep(interval)

        results = await asyncio.gather(
            *tasks,
            return_exceptions=True
        )

        return results

async def generate_continuous_workload(
    duration,
    workload_type,
    routing_strategy,
    requests_per_second,
    max_concurrency=10
):
    if requests_per_second <= 0:
        raise ValueError("Request rate must be positive")

    if duration <= 0 or max_concurrency <= 0:
        raise ValueError("Duration and concurrency must be positive")

    interval = 1 / requests_per_second

    tasks = set()
    results = []

    start_time = time.perf_counter()

    async with httpx.AsyncClient(timeout=60.0) as client:

        while time.perf_counter() - start_time < duration:

            completed = {
                task for task in tasks
                if task.done()
            }

            if completed:
                results.extend(
                    await asyncio.gather(
                        *completed,
                        return_exceptions=True
                    )
                )

                tasks.difference_update(completed)

            if len(tasks) < max_concurrency:

                task = asyncio.create_task(
                    send_request(
                        client,
                        workload_type,
                        routing_strategy
                    )
                )

                tasks.add(task)

            await asyncio.sleep(interval)

        if tasks:
            results.extend(
                await asyncio.gather(
                    *tasks,
                    return_exceptions=True
                )
            )

    return results

if __name__ == "__main__":

    start_time = time.perf_counter()

    results = asyncio.run(
        results = asyncio.run(
            generate_continuous_workload(
                duration=30,
                workload_type="medium",
                routing_strategy="least-connections",
                requests_per_second=2,
                max_concurrency=6
    )
)
    )

    total_time = time.perf_counter() - start_time

    metrics = calculate_metrics(results, total_time)

    for key, value in metrics.items():
        print(f"{key}: {value}")    
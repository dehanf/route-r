import asyncio
import httpx
import time
import os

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
        
if __name__ == "__main__":

    start_time = time.perf_counter()

    results = asyncio.run(
        generate_workload(
            num_requests=10,
            workload_type="medium",
            routing_strategy="least-connections",
            requests_per_second=2
        )
    )

    for result in results:
        print(result)

    print("Total time:", time.perf_counter() - start_time)
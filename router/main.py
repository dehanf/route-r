from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Literal

import asyncio
import httpx
import time

from routing import RoundRobinRouter,LeastConnectionsRouter, MODEL_SERVERS

app = FastAPI(title="ModelRoute Inference Router")

rr_router = RoundRobinRouter(MODEL_SERVERS)
lc_router = LeastConnectionsRouter(MODEL_SERVERS)


class InferenceRequest(BaseModel):
    workload_type: Literal["small", "medium", "large"]
    routing_strategy: Literal[
        "round-robin", "least-connections"
    ] = "round-robin"

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "inference-router"
    }  

async def model_health(client, server):
    try:
        response = await client.get(f"{server['url'].rstrip('/')}/health")
        response.raise_for_status()
        if response.json().get("status") == "healthy":
            return "healthy"
    except (httpx.HTTPError, ValueError, AttributeError):
        pass
    return "unavailable"


@app.get("/health/services")
async def service_health():
    async with httpx.AsyncClient(timeout=1.5) as client:
        statuses = await asyncio.gather(
            *(model_health(client, server) for server in MODEL_SERVERS)
        )
    return {
        **health(),
        "models": {
            server["name"]: status
            for server, status in zip(MODEL_SERVERS, statuses)
        },
    }

@app.post("/inference")
async def inference(request: InferenceRequest):

    if request.routing_strategy == "round-robin":
        router = rr_router
    elif request.routing_strategy == "least-connections":
        router = lc_router
    
    server = router.select_server()

    start_time = time.perf_counter()

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{server['url']}/inference",
                json={
                    "workload_type": request.workload_type
                }
            )
            response.raise_for_status()
            
        total_latency = (time.perf_counter() - start_time)* 1000
        return {
            "routing_strategy": request.routing_strategy,
            "selected_server": server["name"],
            "total_latency_ms": round(total_latency, 2),
            "result": response.json()
        }
    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=502,
            detail=f"Model server request failed: {str(e)}"
        )
    finally:
        if request.routing_strategy == "least-connections":
            lc_router.release_server(server)   
            



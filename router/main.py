from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Literal

import httpx
import time

from routing import RoundRobinRouter, MODEL_SERVERS

app = FastAPI(title="ModelRoute Inference Router")

router = RoundRobinRouter(MODEL_SERVERS)

class InferenceRequest(BaseModel):
    workload_type: Literal["small", "medium", "large"]

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "inference-router"
    }  

@app.post("/inference")
async def inference(request: InferenceRequest):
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
            "routing_strategy": "round-robin",
            "selected_server": server["name"],
            "total_latency_ms": round(total_latency, 2),
            "result": response.json()
        }
    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=502,
            detail=f"Model server request failed: {str(e)}"
        )



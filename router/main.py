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
    }   \

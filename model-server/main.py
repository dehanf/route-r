from fastapi import FastAPI,HTTPException
from pydantic import BaseModel 
from simulator import simulate_inference

import os 
import socket

app = FastAPI(title="ModelRoute Inference Server")


MODEL_NAME = os.getenv("MODEL_NAME", "model-a")
HOSTNAME = socket.gethostname() 

class InferenceRequest(BaseModel):
    workload_type: str


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model_name": MODEL_NAME,
        "hostname": HOSTNAME    
    }

@app.post("/inference")
def inference(request: InferenceRequest):
    try:
        result = simulate_inference(request.workload_type)
        return {
            "model_name": MODEL_NAME,
            "hostname": HOSTNAME,
            **result
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
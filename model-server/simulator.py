import hashlib
import time 
import os

WORKLOAD_PROFILES = {
    "small":{
        "input_tokens": 100,
        "output_tokens": 200,
        "multiplier": 1
    },
    "medium":{
        "input_tokens": 500,
        "output_tokens": 1000,
        "multiplier": 4
    },
    "large":{
        "input_tokens": 1000,
        "output_tokens": 2000,
        "multiplier": 16
    }
}

BASE_ITERATIONS = int (os.getenv("BASE_ITERATIONS", 100000))

def perform_computation(iterations):
    """
    Simulates a CPU-bound computation by performing a number of iterations of hashing.
    """
    for i in range(iterations):
        hashlib.sha256(str(i).encode()).hexdigest()


def simulate_inference(workload_type):
    if workload_type not in WORKLOAD_PROFILES:
        raise ValueError("Invalid workload type")

    profile = WORKLOAD_PROFILES[workload_type]

    iterations = BASE_ITERATIONS * profile["multiplier"]

    start_time = time.perf_counter()

    perform_computation(iterations)

    latency_ms = (time.perf_counter() - start_time) * 1000

    return {
        "workload_type": workload_type,
        "input_tokens": profile["input_tokens"],
        "output_tokens": profile["output_tokens"],
        "iterations": iterations,
        "latency_ms": round(latency_ms, 2)
    }
if __name__ == "__main__":
    for workload_type in WORKLOAD_PROFILES:
        result = simulate_inference(workload_type)
        print(result)
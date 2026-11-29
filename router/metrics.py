import statistics
import math
from collections import Counter


def calculate_metrics(results, total_time):

    # Separate successful and failed requests
    successful = [
        result for result in results
        if isinstance(result, dict)
    ]

    total_requests = len(results)
    successful_requests = len(successful)
    failed_requests = total_requests - successful_requests

    # Extract request latencies
    latencies = [
        result["total_latency_ms"]
        for result in successful
    ]

    # Calculate average latency
    average_latency = (
        statistics.mean(latencies)
        if latencies else 0
    )

    # Calculate P95 latency
    sorted_latencies = sorted(latencies)

    p95_latency = (
        sorted_latencies[
            math.ceil(0.95 * len(sorted_latencies)) - 1
        ]
        if sorted_latencies else 0
    )

    # Calculate throughput
    throughput = (
        successful_requests / total_time
        if total_time > 0 else 0
    )

    # Calculate success rate
    success_rate = (
        successful_requests / total_requests * 100
        if total_requests > 0 else 0
    )

    # Calculate request distribution
    model_distribution = Counter(
        result["selected_server"]
        for result in successful
    )

    # Return calculated metrics
    return {
        "total_requests": total_requests,
        "successful_requests": successful_requests,
        "failed_requests": failed_requests,
        "average_latency_ms": round(average_latency, 2),
        "p95_latency_ms": round(p95_latency, 2),
        "throughput": round(throughput, 2),
        "success_rate": round(success_rate, 2),
        "model_distribution": dict(model_distribution)
    }
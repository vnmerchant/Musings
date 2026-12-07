#!/usr/bin/env python3
"""
Prototype simulation of bpf-gpu-server findings:
Moving GPU request loop into kernel (sockmap + BPF + io_uring) vs native epoll.
Based on measurements from https://eunomia.dev/blog/2026/10/17/bpf-gpu-server/
and https://github.com/yunwei37/bpf-gpu-server

Models per-request CPU costs and simple queueing latency vs GPU capacity.
"""

import json
import math
from pathlib import Path

# Measured costs from blog (FFT at 1000 req/s, µs)
# Source: https://eunomia.dev/blog/2026/10/17/bpf-gpu-server/
costs = {
    "native_epoll": {"user": 11.3, "system": 26.2, "total": 37.56},
    "kernel_owned": {"user": 2.8, "system": 35.2, "total": 37.96},
}

# LLM results
# Source: same blog
llm = {
    "throughput_tok_s": 11645,
    "p99_kernel_ms": 3304,
    "p99_native_ms": 3314,
    "cpu_kernel_ms_per_req": 0.835,
    "cpu_native_ms_per_req": 0.812,
}

# Capacity effect (native transport, 192 req/s)
# Source: blog - raising 16->32 slots cut P99 from ~3337ms to 217ms
capacity_effect = {
    "slots_16_p99_ms": 3337,
    "slots_32_p99_ms": 217,
    "req_rate": 192,
}

def simulate_queueing_latency(slots, arrival_rate, service_time_ms=86, run_seconds=60):
    """Simple M/D/n approximation or queue growth model for illustration.
    When arrival > capacity, queue grows linearly.
    service_time from blog ~86ms generation.
    """
    capacity_rps = slots / (service_time_ms / 1000.0)  # rough
    if arrival_rate <= capacity_rps * 0.9:
        # stable, P99 ~ few * service
        return service_time_ms * 2.5
    else:
        # overload, queue grows
        excess = arrival_rate - capacity_rps
        queue_growth = excess * run_seconds
        extra_wait = queue_growth * (service_time_ms / slots)  # rough
        return service_time_ms + extra_wait

results = {
    "cost_breakdown_us": costs,
    "llm_results": llm,
    "capacity_effect": capacity_effect,
    "simulated_latencies_ms": {},
    "insights": [
        "TCP/IP stack is the cost floor; relocating the loop moves user time to system time with ~1% total change.",
        "Capacity (GPU slots) dominates tail latency more than transport placement.",
        "TCP_NODELAY critical for small streamed replies (40ms gaps otherwise).",
    ],
    "sources": [
        "https://eunomia.dev/blog/2026/10/17/bpf-gpu-server/",
        "https://github.com/yunwei37/bpf-gpu-server",
    ]
}

for slots in [8, 16, 32, 64]:
    results["simulated_latencies_ms"][str(slots)] = round(
        simulate_queueing_latency(slots, 192), 1
    )

out_path = Path("results.json")
with open(out_path, "w") as f:
    json.dump(results, f, indent=2)

print(json.dumps(results, indent=2))
print(f"Wrote {out_path}")

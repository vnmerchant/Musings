#!/usr/bin/env python3
"""
Prototype: lightweight async job queue for audio processing jobs,
inspired by Django + RQ (Redis Queue) for small-scale pipelines.

Simulates:
- Sync sequential processing
- Concurrent workers (ThreadPool) mimicking RQ workers
- Simple audio job: generate sine wave, compute RMS, apply gain

Beyond the tweet: benchmark throughput and latency for small-scale audio jobs.
"""
import time
import math
import random
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
import matplotlib.pyplot as plt
import numpy as np

def process_audio_job(job_id: int, duration_s: float = 0.1, sample_rate: int = 8000) -> dict:
    """Toy audio processing: generate sine, compute energy, apply gain."""
    n_samples = int(duration_s * sample_rate)
    t = np.linspace(0, duration_s, n_samples, endpoint=False)
    freq = 440 + (job_id % 200)  # vary pitch
    sine = np.sin(2 * math.pi * freq * t)
    # Simulate some work: RMS + simple filter-like op
    rms = float(np.sqrt(np.mean(sine ** 2)))
    gain = 0.8
    processed = sine * gain
    peak = float(np.max(np.abs(processed)))
    # Tiny sleep to mimic I/O or FFmpeg-like cost
    time.sleep(0.002 + random.random() * 0.003)
    return {
        "job_id": job_id,
        "rms": round(rms, 4),
        "peak": round(peak, 4),
        "n_samples": n_samples,
    }

def run_sync(n_jobs: int) -> float:
    start = time.perf_counter()
    results = [process_audio_job(i) for i in range(n_jobs)]
    elapsed = time.perf_counter() - start
    return elapsed, results

def run_concurrent(n_jobs: int, n_workers: int) -> float:
    start = time.perf_counter()
    results = []
    with ThreadPoolExecutor(max_workers=n_workers) as ex:
        futures = [ex.submit(process_audio_job, i) for i in range(n_jobs)]
        for fut in as_completed(futures):
            results.append(fut.result())
    elapsed = time.perf_counter() - start
    return elapsed, results

def main():
    n_jobs = 50
    worker_counts = [1, 2, 4, 8]
    results = {}

    # Sync baseline (1 "worker")
    sync_time, _ = run_sync(n_jobs)
    results["sync"] = {"time_s": round(sync_time, 3), "throughput_jobs_per_s": round(n_jobs / sync_time, 2)}

    for w in worker_counts:
        t, _ = run_concurrent(n_jobs, w)
        results[f"workers_{w}"] = {
            "time_s": round(t, 3),
            "throughput_jobs_per_s": round(n_jobs / t, 2),
            "speedup_vs_sync": round(sync_time / t, 2),
        }

    print(json.dumps(results, indent=2))

    # Plot
    labels = ["sync"] + [f"{w}w" for w in worker_counts]
    times = [results["sync"]["time_s"]] + [results[f"workers_{w}"]["time_s"] for w in worker_counts]
    throughputs = [results["sync"]["throughput_jobs_per_s"]] + [results[f"workers_{w}"]["throughput_jobs_per_s"] for w in worker_counts]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    ax1.bar(labels, times, color=["#888"] + ["#4C78A8"] * len(worker_counts))
    ax1.set_ylabel("Wall time (s)")
    ax1.set_title(f"Audio jobs wall time (N={n_jobs})")
    ax2.bar(labels, throughputs, color=["#888"] + ["#54A24B"] * len(worker_counts))
    ax2.set_ylabel("Throughput (jobs/s)")
    ax2.set_title("Throughput")
    plt.tight_layout()
    plt.savefig("/workspace/artifacts/adkil_rq_benchmark.png", dpi=120)
    print("Saved plot to /workspace/artifacts/adkil_rq_benchmark.png")

    with open("/workspace/artifacts/adkil_rq_results.json", "w") as f:
        json.dump({"n_jobs": n_jobs, "results": results}, f, indent=2)

if __name__ == "__main__":
    main()

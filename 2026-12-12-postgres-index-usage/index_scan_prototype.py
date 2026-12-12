#!/usr/bin/env python3
"""
Toy prototype: sequential scan vs index lookup cost model
Inspired by real Postgres case: 3.9M rows JSON metadata, seq scan ~288s vs bitmap index scan 5.8ms
Sources: tweet image numbers; Postgres docs on index usage.
"""
import time
import random
import json

# Scale down for demo but preserve ratio: N=100_000 instead of 3.9M
N = 100_000
SELECTIVITY = 0.001  # ~100 matching rows
SEED = 42
random.seed(SEED)

# Synthetic data: list of dicts simulating rows with a filterable key
print(f"Building {N} rows...")
rows = []
target_key = "stale_cleanup_required"
for i in range(N):
    rows.append({
        "id": i,
        "metadata": {"flag": target_key if random.random() < SELECTIVITY else "other"},
        "payload": "x" * 100  # detoasting cost proxy
    })

# Build simple hash index
print("Building index...")
index = {}
for i, row in enumerate(rows):
    key = row["metadata"]["flag"]
    if key not in index:
        index[key] = []
    index[key].append(i)

def seq_scan(rows, target):
    t0 = time.perf_counter()
    matches = []
    for row in rows:
        # Simulate detoasting / full row touch
        if row["metadata"]["flag"] == target:
            matches.append(row["id"])
    t1 = time.perf_counter()
    return matches, (t1 - t0) * 1000  # ms

def index_scan(index, rows, target):
    t0 = time.perf_counter()
    ids = index.get(target, [])
    matches = [rows[i]["id"] for i in ids]
    t1 = time.perf_counter()
    return matches, (t1 - t0) * 1000  # ms

print("Running seq scan...")
m1, t_seq = seq_scan(rows, target_key)
print("Running index scan...")
m2, t_idx = index_scan(index, rows, target_key)

assert sorted(m1) == sorted(m2), "Results mismatch"
speedup = t_seq / t_idx if t_idx > 0 else float("inf")

results = {
    "n_rows": N,
    "matching_rows": len(m1),
    "seq_scan_ms": round(t_seq, 3),
    "index_scan_ms": round(t_idx, 3),
    "speedup_x": round(speedup, 1),
    "real_world_reference": {
        "seq_ms": 287899,
        "index_ms": 5.8,
        "speedup_approx": 50000,
        "source": "https://x.com/_dylanga/status/2114459332788080806 image"
    }
}
print(json.dumps(results, indent=2))

with open("results.json", "w") as f:
    json.dump(results, f, indent=2)
print("Wrote results.json")

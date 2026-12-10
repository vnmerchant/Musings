#!/usr/bin/env python3
"""
Toy prototype of Adaptive Integer Compression (AIC) inspired by TimescaleDB.

Selects among simplified encodings per block of 256 integers:
- RLE: run-length (value, count)
- DELTA: successive deltas (base + deltas)
- FOR: frame-of-reference (min + residuals bitpacked conceptually)
- DICT: dictionary for low cardinality
- RAW: baseline

Measures compression ratios on synthetic distributions.
Sources: https://www.tigerdata.com/docs/learn/columnar-storage/compression-methods
         https://github.com/timescale/timescaledb/blob/main/tsl/src/compression/algorithms/aic/README.md
"""

import json
import math
import random
import time
from typing import List, Tuple, Dict, Any

BLOCK_SIZE = 256

def bits_needed(n: int) -> int:
    if n == 0:
        return 1
    return max(1, math.ceil(math.log2(abs(n) + 1)) + (1 if n < 0 else 0))

def estimate_size_rle(values: List[int]) -> int:
    if not values:
        return 0
    size = 0
    i = 0
    while i < len(values):
        val = values[i]
        count = 1
        while i + count < len(values) and values[i + count] == val:
            count += 1
        # store value + count (assume 8+4 bytes conceptually, but in bits: value bits + 16 for count)
        size += bits_needed(val) + 16
        i += count
    return size

def estimate_size_delta(values: List[int]) -> int:
    if not values:
        return 0
    base = values[0]
    size = bits_needed(base) + 8  # base + count header
    for i in range(1, len(values)):
        delta = values[i] - values[i-1]
        size += bits_needed(delta)
    return size

def estimate_size_for(values: List[int]) -> int:
    if not values:
        return 0
    mn = min(values)
    residuals = [v - mn for v in values]
    max_res = max(residuals) if residuals else 0
    bits_per = bits_needed(max_res)
    size = bits_needed(mn) + 8 + len(values) * bits_per
    return size

def estimate_size_dict(values: List[int]) -> int:
    if not values:
        return 0
    unique = list(set(values))
    k = len(unique)
    if k > 64:  # not beneficial
        return 10**9
    dict_bits = sum(bits_needed(u) for u in unique) + 8 * k  # keys
    index_bits = math.ceil(math.log2(k)) if k > 1 else 1
    size = dict_bits + len(values) * index_bits
    return size

def choose_best(values: List[int]) -> Tuple[str, int]:
    candidates = {
        "RLE": estimate_size_rle(values),
        "DELTA": estimate_size_delta(values),
        "FOR": estimate_size_for(values),
        "DICT": estimate_size_dict(values),
        "RAW": len(values) * 64,  # 64-bit baseline
    }
    best = min(candidates, key=candidates.get)
    return best, candidates[best]

def generate_datasets(n_blocks: int = 20) -> Dict[str, List[List[int]]]:
    random.seed(42)
    datasets = {
        "constant": [],
        "linear": [],
        "low_cardinality": [],
        "random_small": [],
        "random_large": [],
        "mixed": [],
    }
    for _ in range(n_blocks):
        # constant
        val = random.randint(-1000, 1000)
        datasets["constant"].append([val] * BLOCK_SIZE)
        # linear (time-like)
        start = random.randint(0, 10**9)
        step = random.randint(1, 100)
        datasets["linear"].append([start + i * step for i in range(BLOCK_SIZE)])
        # low cardinality
        cards = random.sample(range(-50, 50), random.randint(2, 10))
        datasets["low_cardinality"].append([random.choice(cards) for _ in range(BLOCK_SIZE)])
        # random small range
        datasets["random_small"].append([random.randint(0, 255) for _ in range(BLOCK_SIZE)])
        # random large
        datasets["random_large"].append([random.randint(-(2**31), 2**31 - 1) for _ in range(BLOCK_SIZE)])
        # mixed
        mix = []
        for i in range(BLOCK_SIZE):
            if i % 10 == 0:
                mix.append(random.randint(0, 100))
            else:
                mix.append(mix[-1] if mix else 0)
        datasets["mixed"].append(mix)
    return datasets

def run_experiment() -> Dict[str, Any]:
    datasets = generate_datasets()
    results = {}
    for name, blocks in datasets.items():
        total_raw = 0
        total_best = 0
        choices = {}
        for block in blocks:
            raw = len(block) * 64
            best_name, best_size = choose_best(block)
            total_raw += raw
            total_best += best_size
            choices[best_name] = choices.get(best_name, 0) + 1
        ratio = total_raw / total_best if total_best > 0 else 1.0
        results[name] = {
            "compression_ratio": round(ratio, 2),
            "choices": choices,
            "avg_bits_per_value": round(total_best / (len(blocks) * BLOCK_SIZE), 2),
        }
    return results

if __name__ == "__main__":
    start = time.time()
    results = run_experiment()
    elapsed = time.time() - start
    results["meta"] = {"elapsed_sec": round(elapsed, 3), "block_size": BLOCK_SIZE}
    print(json.dumps(results, indent=2))
    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("Results saved.")

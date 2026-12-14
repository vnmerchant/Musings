#!/usr/bin/env python3
"""
Minimal URL shortener prototype + cache ablation benchmark.
Inspired by the ~160-line C+SQLite shortener, but in Python for rapid experimentation.
Focus: lookup latency with vs without in-memory cache, and base62 short-code generation.
"""

import sqlite3
import time
import random
import string
import json
import os
from collections import OrderedDict

# Base62 alphabet (0-9, a-z, A-Z)
BASE62 = string.digits + string.ascii_lowercase + string.ascii_uppercase

def to_base62(n: int) -> str:
    if n == 0:
        return "0"
    digits = []
    while n:
        digits.append(BASE62[n % 62])
        n //= 62
    return "".join(reversed(digits))

class URLShortener:
    def __init__(self, db_path=":memory:", cache_size=0):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_code TEXT UNIQUE,
                long_url TEXT,
                created_at REAL
            )
        """)
        self.conn.commit()
        # Simple LRU cache: short_code -> long_url
        self.cache = OrderedDict()
        self.cache_size = cache_size
        self.hits = 0
        self.misses = 0

    def shorten(self, long_url: str) -> str:
        # Use rowid as the numeric id, then encode to base62
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO urls (short_code, long_url, created_at) VALUES (?, ?, ?)",
            ("tmp", long_url, time.time()),
        )
        rowid = cur.lastrowid
        short_code = to_base62(rowid)
        cur.execute("UPDATE urls SET short_code = ? WHERE id = ?", (short_code, rowid))
        self.conn.commit()
        return short_code

    def resolve(self, short_code: str) -> str | None:
        # Cache lookup
        if self.cache_size > 0 and short_code in self.cache:
            self.hits += 1
            # Move to end (most recent)
            self.cache.move_to_end(short_code)
            return self.cache[short_code]

        self.misses += 1
        cur = self.conn.cursor()
        cur.execute("SELECT long_url FROM urls WHERE short_code = ?", (short_code,))
        row = cur.fetchone()
        if row is None:
            return None
        long_url = row[0]
        if self.cache_size > 0:
            if len(self.cache) >= self.cache_size:
                self.cache.popitem(last=False)  # evict oldest
            self.cache[short_code] = long_url
        return long_url

    def stats(self):
        total = self.hits + self.misses
        hit_rate = self.hits / total if total else 0
        return {"hits": self.hits, "misses": self.misses, "hit_rate": hit_rate}

def benchmark(n_urls=10000, n_lookups=50000, cache_sizes=None):
    if cache_sizes is None:
        cache_sizes = [0, 100, 500, 1000, 5000]

    results = []
    # Seed with deterministic data
    random.seed(42)
    sample_urls = [f"https://example.com/path/{i}?q={random.randint(1,100000)}" for i in range(n_urls)]

    for cache_size in cache_sizes:
        shortener = URLShortener(db_path=":memory:", cache_size=cache_size)
        # Insert all
        codes = []
        t0 = time.perf_counter()
        for url in sample_urls:
            codes.append(shortener.shorten(url))
        insert_time = time.perf_counter() - t0

        # Lookup workload: 80% hot keys (first 10%), 20% random
        hot_codes = codes[: max(1, n_urls // 10)]
        lookups = []
        for _ in range(n_lookups):
            if random.random() < 0.8:
                lookups.append(random.choice(hot_codes))
            else:
                lookups.append(random.choice(codes))

        t0 = time.perf_counter()
        for code in lookups:
            shortener.resolve(code)
        lookup_time = time.perf_counter() - t0
        avg_latency_us = (lookup_time / n_lookups) * 1e6

        stats = shortener.stats()
        results.append({
            "cache_size": cache_size,
            "insert_time_s": round(insert_time, 4),
            "lookup_time_s": round(lookup_time, 4),
            "avg_latency_us": round(avg_latency_us, 2),
            "hit_rate": round(stats["hit_rate"], 4),
            "hits": stats["hits"],
            "misses": stats["misses"],
        })
        print(f"cache={cache_size}: avg={avg_latency_us:.2f}µs hit_rate={stats['hit_rate']:.2%}")

    return results

if __name__ == "__main__":
    print("Running URL shortener cache ablation...")
    results = benchmark()
    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("Wrote results.json")
    print(json.dumps(results, indent=2))

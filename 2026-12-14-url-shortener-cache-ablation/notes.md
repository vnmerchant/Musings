# URL Shortener Cache Ablation (2026-12-14)

Inspired by a liked tweet discussing a minimal ~160-line C + SQLite URL shortener and the classic system-design follow-up of scaling it to billions of redirects/day.

## Source tweet
- Author: @0xlelouch_ quoting @TrisH0x2A
- ID: 1990140260202999824
- Claim: A ~160-line C+SQLite shortener is a nice toy; real systems need edge caching, Redis, sharding, etc. to handle high redirect volume.

## Experiment
Python prototype of a minimal shortener:
- SQLite table with autoincrement id → base62 short code (collision-free by construction).
- Optional LRU in-memory cache (OrderedDict).
- Benchmark: 10k URLs inserted, 50k lookups with 80% traffic on the hottest 10% of keys.

### Results (local machine, :memory: SQLite)

| Cache size | Avg latency (µs) | Hit rate |
|------------|------------------|----------|
| 0          | 2.73             | 0%       |
| 100        | 3.74             | 6.6%     |
| 500        | 2.38             | 32.1%    |
| 1000       | 1.79             | 59.4%    |
| 5000       | 0.88             | 85.9%    |

Small caches can add overhead; larger caches give clear wins on a skewed workload. At cache size 5000 (50% of working set) we see ~3× lower latency than the uncached baseline.

## Key facts & sources
- Typical design assumptions for a large shortener: 100:1 read:write ratio, ~500 B per record, billions of redirects/day.  
  Source: https://www.geeksforgeeks.org/system-design/system-design-url-shortening-service/
- Base62 encoding of a sequential id is a common collision-free short-code strategy (62^7 ≈ 3.5 × 10^12 possible codes).  
  Source: https://getarchboard.app/blog/url-shortener-system-design
- Caching popular short→long mappings is the primary way to keep the hot path off the database.  
  Source: https://thecodinggopher.substack.com/p/designing-a-url-shortener
- Cache hit rates of 90%+ can reduce database QPS by an order of magnitude under realistic skew.  
  Source: https://dev.to/mangeshmandlik/designing-a-url-shortener-architecture-base62-redis-caching-scaling-576n

## Visual
`cache_ablation.png` — dual-axis plot of latency and hit rate vs cache size.

## Code
`experiment.py` — self-contained prototype + benchmark.

## Insights
Even a tiny in-process cache captures a large fraction of the value on the classic hot-key shortener workload. The jump from “toy SQLite” to “production redirect path” is mostly about (1) keeping the hot set in memory or at the edge and (2) making short-code generation collision-free and fast. The 160-line core remains a reasonable starting point for the mapping itself.

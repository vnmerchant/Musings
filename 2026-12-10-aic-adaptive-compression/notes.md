# Adaptive Integer Compression (AIC) Toy Experiment

**Date**: 2026-12-10  
**Inspired by**: Liked tweet by @michaelfreedman (ID 2116193408587100426) on TimescaleDB Adaptive Integer Compression.  
**Source tweet**: https://x.com/michaelfreedman/status/2116193408587100426

## Claim from tweet
AIC adaptively chooses among six different encodings for each block. Combined with SIMD bitpacking: 5–7x faster decompression, 1.5x faster median queries, ~10% smaller databases. Compressed batches can fit inline (avoid Postgres TOAST).

## Official sources
- TimescaleDB docs: AIC splits column into blocks, encodes each with cheapest of: run-length, delta run-length, frame-of-reference, delta frame-of-reference, dictionary, or patched frame-of-reference. https://www.tigerdata.com/docs/learn/columnar-storage/compression-methods
- Implementation README: Blocks up to 256 values. Encoders: RLE, DELTA_RLE, FOR, DFOR, DICT, PFOR. Analyzer picks lowest cost (best compression ratio). Uses FastLanes for bitpacking / SIMD. https://github.com/timescale/timescaledb/blob/main/tsl/src/compression/algorithms/aic/README.md
- PR introducing AIC: https://github.com/timescale/timescaledb/pull/10626 (enabled by default in 2.32.0)
- Blog summary (via aggregator): improves isolated integer ratios ~50%, DB storage ~10%, 5-7x faster isolated decompression, ~50% median query speedup. https://www.tigerdata.com/blog/adaptive-integer-compression-aic-in-timescaledb

## Toy prototype
`aic_toy.py` implements simplified cost estimators for RLE, DELTA, FOR, DICT, RAW on synthetic blocks of 256 integers across distributions (constant, linear, low-cardinality, random small/large, mixed). Selects the cheapest per block.

### Results (see results.json)
- Constant: 643.8x (all RLE)
- Linear: 10.9x (DELTA)
- Low cardinality: 19.0x (DICT)
- Random small: 9.3x (DELTA)
- Random large: 2.1x (DELTA)
- Mixed: 42.8x (DELTA)

Adaptive selection matches expected best encoder for each distribution. Real AIC adds SIMD bitpacking, DFOR/PFOR, null handling, and production tuning for decompression speed.

## Insights
- No single encoding wins everywhere; adaptivity is key for mixed time-series integer columns.
- High ratios on structured/low-entropy data; modest on high-entropy random.
- Smaller compressed size helps avoid TOAST (Postgres external storage), reducing I/O as noted in the tweet.
- Toy is size-only; real gains also come from vectorized decode paths.

## Visual
compression_ratios.png — bar chart of ratios by distribution (local artifacts; binary not pushed).

## Next steps / collab
Full FastLanes-style bitpacking + PFOR exceptions, or measure actual decode throughput vs fixed delta-delta. Open to PRs or discussions.

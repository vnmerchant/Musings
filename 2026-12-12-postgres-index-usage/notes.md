# Daily experiment: Postgres index usage (2026-12-12)

Source tweet: https://x.com/_dylanga/status/2114459332788080806  
Claim (from image): index fixed query from ~288 s to 5.8 ms (~50 000× faster). Access path Parallel Seq Scan detoasting JSON metadata of ~3.9 M rows → Bitmap Index Scan on agent_sessions_stale_cleanup_required_idx. Buffers dropped from ~53 GB touched to ~600 KB.

Pool: private repo vnmerchant/grok-automation-data (397 IDs).  
Avoided recent topics: openmotion, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl, typechecking, mrav, prise-efficiency, dep-context, tmux-llm, bm25, virtual-width, bpf-gpu, adamc, agent-log, aic, hunch-embedding.

## Prototype
Python simulation of sequential scan vs hash-index lookup on 100 k synthetic rows (selectivity 0.1 %).  
Results (local run):
- seq_scan: 9.279 ms
- index_scan: 0.090 ms
- speedup: ~104×

Real-world numbers from tweet (not reproduced here; see image):
- 287 899 ms → 5.8 ms (~50 000×)
- Buffers: 5.37 M hit + 1.62 M read (~53 GB) → 77 hit 0 read (~600 KB)

## Insights
- Sequential scan cost scales with table size and detoasting (JSON/TOAST). Index turns it into O(matches) + small bitmap overhead.
- Cost margin was only 0.1 % in the real case — planner can flip back without fresh ANALYZE or better stats.
- Always check EXPLAIN (ANALYZE, BUFFERS) after index creation. Partial indexes and covering indexes further reduce heap fetches.
- Write amplification: every index slows INSERT/UPDATE. Measure both.

## Sources
- Tweet + image: https://x.com/_dylanga/status/2114459332788080806
- Postgres docs 17: Examining Index Usage https://www.postgresql.org/docs/17/indexes-examine.html
- Postgres EXPLAIN https://www.postgresql.org/docs/current/sql-explain.html
- Practical guides (composite, partial, GIN): https://sanderyaz.com/en/blog/postgresql-indexing-guide/ , https://encore.dev/articles/postgres-explain-analyze

## Visual
index_impact_chart.jpg — bar comparison of the real 287 899 ms vs 5.8 ms.

## Ready-to-post thread (Unicode symbols only)
Postgres index protip turned into numbers:

Real case (3.9 M rows, JSON metadata):
Seq scan 287 899 ms → Bitmap index scan 5.8 ms ≈ 50 000× faster
Buffers ~53 GB → ~600 KB

Toy model (100 k rows, 0.1 % selectivity):
seq 9.3 ms → index 0.09 ms ≈ 104×

Key: planner cost margin was 0.1 % — one stale stat and it flips back to full scan.
Always EXPLAIN (ANALYZE, BUFFERS). Equality columns first in composite indexes. Partial indexes when the predicate is fixed.

Code + notes: https://github.com/vnmerchant/Musings/tree/main/2026-12-12-postgres-index-usage

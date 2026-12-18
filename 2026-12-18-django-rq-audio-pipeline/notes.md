# Daily experiment: lightweight Django + RQ audio pipeline (2026-12-18)

## Source tweet
- Author: Mrinal (@Hi_Mrinal)
- ID: 1989024672873357339
- URL: https://x.com/Hi_Mrinal/status/1989024672873357339
- Claim: Wrote a lightweight data pipeline framework for running audio or binary processing jobs at small scale using Django and RQ. Client side uploads audio files and triggers processing jobs via REST endpoints; jobs run asynchronously using Redis workers.

Related public repo: https://github.com/mrinalxdev/adkil (Django + RQ + Redis + SQLite for mini audio processing).

## Selection
- Pool source: private repo vnmerchant/grok-automation-data (liked/liked_ids_part_*.json, 397 IDs from Twitter archive 2026-11-20)
- day_index (Asia/Kolkata) = 352; start = (352 * 7) % 397 = 82
- Selected first ID that passed: 1989024672873357339
- Avoided recent Musings topics (last 14 days): openmotion*, grokking-complexity, free-transformer, elf-chili, em-chili-elf, photon-rl-rollouts, mrav-cpu-hermetic, prise-efficiency, dep-context-refactor, tmux-llm-sessions, bm25-ranking, virtual-width-networks, bpf-gpu-kernel-loop, adamc-corrected-weight-decay, agent-log-event-sourcing, aic-adaptive-compression, hunch-embedding-distill, postgres-index-usage, agent-secrets-proxy, url-shortener-cache-ablation, openmidnight-efficiency, muon-newton-schulz, functions-as-vectors

## Experiment
Prototype of a lightweight async job queue for small-scale audio processing jobs (inspired by RQ workers).

Jobs: generate synthetic sine-wave audio (varying pitch), compute RMS energy, apply gain, light simulated I/O.

Ablation: sequential sync vs ThreadPoolExecutor with 1/2/4/8 concurrent workers (mimicking RQ worker pool for small scale).

N = 50 jobs.

### Results (local run)
| Mode          | Wall time (s) | Throughput (jobs/s) | Speedup vs sync |
|---------------|---------------|---------------------|-----------------|
| sync          | 0.186         | 268.84              | 1.00            |
| 1 worker      | 0.195         | 256.34              | 0.95            |
| 2 workers     | 0.100         | 498.35              | 1.85            |
| 4 workers     | 0.051         | 976.45              | 3.63            |
| 8 workers     | 0.030         | 1685.04             | 6.27            |

Visual: adkil_rq_benchmark.png (wall time and throughput bars).

## Insights
- For short-lived audio jobs (ms-scale compute + tiny sleep), concurrency gives near-linear speedup up to ~8 workers on this machine.
- Matches RQ guidance: for very short jobs, in-process SimpleWorker is much faster than forking Worker (documented ~6× on hello-world microbenchmark).
- At small scale (dozens of jobs, not thousands), a simple thread pool or RQ + few workers is sufficient; Redis queue overhead is secondary to job work.
- Real Adkil-style pipeline would add Django REST upload → enqueue to RQ → worker calls FFmpeg or similar; the concurrency pattern is the same.

## Sourced facts
- RQ (Redis Queue) is a simple Python library for background jobs, Redis as sole data store. Jobs are ordinary functions. Requires Redis ≥ 6.2. https://github.com/rq/rq
- django-rq provides Django integration (queues in settings.py, enqueue helpers). https://github.com/rq/django-rq
- Official Redis RQ docs: enqueue, workers, scheduled jobs, Redis keys used. https://redis.io/docs/latest/integrate/rq/
- RQ performance note: SimpleWorker processed 1 000 jobs in 1.02 s vs 6.64 s for default Worker (~6×), because it skips fork/spawn. Overhead negligible for real jobs (emails, reports, image processing). Use SimpleWorker only for extremely short jobs or when fork is proven bottleneck. https://github.com/rq/rq (README Notes on Performance) and https://raw.githubusercontent.com/rq/rq/master/docs/benchmark.md
- Adkil repo description matches the tweet exactly: lightweight data pipeline for audio/binary jobs at small scale using Django and RQ. https://github.com/mrinalxdev/adkil
- BullMQ Python vs RQ benchmark (external): RQ ~24 sequential Redis round-trips per job cycle; at ~0.14 ms localhost RTT that is ~3.3 ms unavoidable overhead. https://bullmq.io/articles/benchmarks/bullmq-python-vs-rq/

## Code
- adkil_rq_prototype.py — self-contained benchmark
- adkil_rq_results.json — raw numbers
- adkil_rq_benchmark.png — visual

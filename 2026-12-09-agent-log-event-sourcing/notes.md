# Daily experiment: agent harness as append-only log (2026-12-09)

## Source tweet
https://x.com/arjunkmrm/status/2118346998961131910  
@arjunkmrm: "As you peel all the layers of what we call an agent harness, what you're left with at the end is an append-only log. This is your pet. Compute can be ephemeral and viewed as a versioned interpreter of the log..."

Quoted context from @markokraemer on separating compute from storage for agent sandboxes (shared versioned filesystem).

## Claim under test
An agent can be reduced to an append-only event log (source of truth). Compute is a pure, versioned interpreter that reconstructs state by replaying the log. This enables determinism, replay for evals, and separation of state from ephemeral compute.

## Related sources (every fact sourced)
- ESAA paper: "Event Sourcing for Autonomous Agents in LLM-Based Software Engineering", arXiv:2602.23193 (2026). Agents emit structured intentions; deterministic orchestrator persists to append-only activity.jsonl and projects verifiable views. Case studies with multi-agent concurrent runs. https://arxiv.org/abs/2602.23193
- "The Log Is the Agent" (Omnara blog, 2026): agent is its history of events; fresh executor can resume from the log alone. https://www.omnara.com/blog/the-log-is-the-agent
- Event Sourcing pattern (Microsoft Azure Architecture): store full series of actions in append-only store; derive state by replay. https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing
- ActiveGraph / log-primary agentic systems: append-only log as source of truth, working graph as deterministic projection. https://www.emergentmind.com/papers/2605.21997
- Hatchery / raw event log memory: append-only log + FTS5 beats specialized memory systems on recall/transfer benchmarks. https://www.startuphub.ai/ai-news/ai-research/2026/keep-agent-memory-as-a-raw-event-log-not-a-summary
- AgentLog (GitHub): lightweight event bus on append-only JSONL for multi-agent workflows. https://github.com/sumant1122/agentlog

## Experiment
Toy Python prototype (`agent_log_prototype.py`):
- `AppendOnlyLog`: immutable sequence of typed events (goal, observe, think, act, tool_result).
- `StateProjector`: pure reducer that replays the entire log to materialize current state (lists of observations/thoughts/actions + completion flag).
- Synthetic session generator.
- Determinism check: two independent replays produce identical state hash.
- Micro-benchmark: replay wall-clock time vs log length (up to ~1850 events).

## Results
- Determinism: state hash identical across replays (c3595c9da966574c for the 81-event sample). Final state correctly marked completed with 20 actions.
- Replay cost (single-threaded pure Python, averaged over 5 runs):
  - 101 events: 0.032 ms
  - 601 events: 0.130 ms
  - 1101 events: 0.239 ms
  - 1849 events: 0.387 ms
- Approximately linear in log length. At this scale, full replay is negligible (<1 ms). Real systems would use snapshots + incremental replay for longer horizons, but the pure-log model remains viable as the source of truth.

See `results.json` and `replay_benchmark.png` (local visual).

## Insights
- The "pet" (durable log) vs "cattle" (ephemeral compute) framing maps cleanly onto classic event sourcing + CQRS. The interpreter can be swapped (different model, different policy) and the same log replayed for offline evals or counterfactuals — exactly the "replay against a new model version gives you an eval for free" observation in the thread replies.
- Separation of state and compute matches the quoted Marko Kraemer point on agent sandbox providers: storage (versioned CoW filesystem / object store) holds the log; compute instances are disposable interpreters.
- Practical limits: pure full replay becomes costly at 10^5–10^6 events; production systems (ESAA, ActiveGraph, Over Easy time-travel FS) therefore combine append-only logs with projections, snapshots, or lazy loading. The invariant remains: state is always derivable from the log.

## Visuals
- replay_benchmark.png — replay time vs log length (generated locally; see artifacts).

## Files
- agent_log_prototype.py
- results.json
- sample_log.jsonl
- notes.md (this file)

Pool source: private GitHub repo vnmerchant/grok-automation-data (liked/liked_ids_part_*.json, 397 IDs).  
Avoided recent Musings topics: openmotion, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl, typechecking, mrav-cpu-hermetic, prise-efficiency, dep-context-refactor, tmux-llm-sessions, bm25-ranking, virtual-width-networks, bpf-gpu-kernel-loop, adamc-corrected-weight-decay.

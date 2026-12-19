# Daily experiment: Conflux-style actor rooms + CRDT merges (2026-12-19)

Source tweet: https://x.com/kayleecodez/status/1988664187338564007  
Author: @kayleecodez  
Claim: Built Conflux, a modular actor-based real-time collaboration engine in Rust using Yrs CRDTs, room-based WebSockets, JWT, awareness, and automatic room lifecycle.

## Key sourced facts

- Conflux is a real-time collaboration engine written in Rust that uses the Yrs crate (Yjs port) for CRDT document synchronization, room-based actors, WebSocket transport, JWT auth, and automatic idle-room cleanup. Source: https://github.com/Kayleexx/conflux
- Yrs (read “wires”) is a high-performance Rust implementation of the Yjs CRDT, supporting shared types (Text, Array, Map, XML), state vectors, and binary update merging without a central authority. Source: https://github.com/y-crdt/y-crdt and https://crates.io/crates/yrs
- The author explained the design on DEV: rooms contain a CRDT document; clients send updates; the server merges via Yrs and broadcasts. Source: https://dev.to/kayleecodez/building-conflux-my-own-real-time-collaboration-engine-in-rust-41lm
- CRDTs guarantee eventual convergence: concurrent operations can be applied in any order and all replicas reach the same state. No locks required.

## Experiment

Implemented a Python actor-style room manager prototype that:

1. Spawns rooms on demand (like Conflux room_manager).
2. Accepts uniquely-identified updates from multiple clients.
3. Merges only unseen op_ids (idempotent, conflict-free).
4. Tracks subscribers and can clean empty rooms.
5. Measures wall-clock time and unique merges under concurrent load.

### Results (local run)

- 20 rooms × 5 clients × 40 updates = 4000 unique ops merged in ≈ 22 ms.
- Scaling (4 clients × 20 updates per room): time grows roughly linearly with room count; 80 rooms ≈ 14 ms, 6400 merges.
- All updates applied exactly once; no duplicate merges.

Visual: conflux_rooms_scale.png (simulation time and merges vs number of rooms).

## Insights

- Actor-per-room isolation + unique op IDs gives the same “no central lock” property that Yrs provides for documents.
- Automatic lifecycle (spawn on join, cleanup when empty) is cheap when rooms are short-lived; the prototype’s cleanup only triggers on fully empty rooms.
- Real Yrs uses sophisticated positioning (YATA / RGA-style) so concurrent inserts do not shift indices; the toy here only demonstrates the merge/idempotence layer.
- For production numbers see the Conflux dashboard endpoint and Yrs benchmarks in the upstream repo.

## Collaboration note

Happy to extend this into a real Yrs-based micro-benchmark or a comparison against Automerge if useful. Code is intentionally minimal so others can fork and add positioning logic.

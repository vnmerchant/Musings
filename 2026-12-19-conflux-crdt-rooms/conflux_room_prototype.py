#!/usr/bin/env python3
"""
Actor-style room simulation inspired by Conflux.
Each room is an actor that receives CRDT updates (ops), merges them,
and broadcasts to subscribers. Demonstrates automatic lifecycle and
conflict-free sync using unique operation IDs.
"""

import json
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Set
import matplotlib.pyplot as plt
import numpy as np

@dataclass
class Update:
    client: str
    op_id: str
    payload: str  # simplified: the "change" description

class RoomActor:
    def __init__(self, room_id: str):
        self.room_id = room_id
        self.applied: Set[str] = set()
        self.subscribers: Set[str] = set()
        self.history: List[Update] = []
        self.created = time.time()

    def join(self, client: str):
        self.subscribers.add(client)

    def leave(self, client: str):
        self.subscribers.discard(client)

    def apply_update(self, upd: Update) -> bool:
        if upd.op_id in self.applied:
            return False  # already seen
        self.applied.add(upd.op_id)
        self.history.append(upd)
        return True

    def is_empty(self) -> bool:
        return len(self.subscribers) == 0

class RoomManager:
    """Actor-style manager that spawns/cleans rooms."""
    def __init__(self):
        self.rooms: Dict[str, RoomActor] = {}
        self.stats = {"rooms_spawned": 0, "updates_merged": 0, "rooms_cleaned": 0}

    def get_or_spawn(self, room_id: str) -> RoomActor:
        if room_id not in self.rooms:
            self.rooms[room_id] = RoomActor(room_id)
            self.stats["rooms_spawned"] += 1
        return self.rooms[room_id]

    def cleanup(self):
        empty = [rid for rid, r in self.rooms.items() if r.is_empty()]
        for rid in empty:
            del self.rooms[rid]
            self.stats["rooms_cleaned"] += 1

    def broadcast(self, room_id: str, upd: Update):
        room = self.get_or_spawn(room_id)
        if room.apply_update(upd):
            self.stats["updates_merged"] += 1
            # In real system: send to all subscribers except origin
            return len(room.subscribers)
        return 0

def simulate_sessions(n_rooms: int = 10, clients_per_room: int = 4, updates_per_client: int = 25) -> dict:
    mgr = RoomManager()
    start = time.perf_counter()

    for r in range(n_rooms):
        room_id = f"room-{r}"
        room = mgr.get_or_spawn(room_id)
        clients = [f"user{r}-{c}" for c in range(clients_per_room)]
        for cl in clients:
            room.join(cl)

        # Concurrent updates
        for cl in clients:
            for u in range(updates_per_client):
                op_id = f"{cl}:{u}"
                upd = Update(cl, op_id, f"edit-{u}")
                mgr.broadcast(room_id, upd)

        # Some leave
        for cl in clients[::2]:
            room.leave(cl)

    mgr.cleanup()
    elapsed_ms = (time.perf_counter() - start) * 1000

    return {
        "n_rooms": n_rooms,
        "clients_per_room": clients_per_room,
        "updates_per_client": updates_per_client,
        "total_unique_ops": n_rooms * clients_per_room * updates_per_client,
        "stats": mgr.stats,
        "elapsed_ms": round(elapsed_ms, 2),
        "active_rooms_after_cleanup": len(mgr.rooms),
    }

if __name__ == "__main__":
    print("=== Conflux-style actor room CRDT simulation ===")
    result = simulate_sessions(20, 5, 40)
    print(json.dumps(result, indent=2))

    # Scaling visual
    room_counts = [5, 10, 20, 40, 80]
    times = []
    merges = []
    for n in room_counts:
        t0 = time.perf_counter()
        res = simulate_sessions(n, 4, 20)
        times.append((time.perf_counter() - t0) * 1000)
        merges.append(res["stats"]["updates_merged"])

    fig, ax1 = plt.subplots(figsize=(8, 5))
    ax1.plot(room_counts, times, "o-", color="tab:blue", label="Wall time (ms)")
    ax1.set_xlabel("Number of concurrent rooms")
    ax1.set_ylabel("Simulation time (ms)", color="tab:blue")
    ax2 = ax1.twinx()
    ax2.plot(room_counts, merges, "s--", color="tab:orange", label="Updates merged")
    ax2.set_ylabel("Unique updates merged", color="tab:orange")
    plt.title("Actor-based room manager: scale of CRDT merges\n(Conflux-inspired automatic lifecycle)")
    fig.tight_layout()
    plt.savefig("/workspace/artifacts/conflux_rooms_scale.png", dpi=150)
    print("Saved /workspace/artifacts/conflux_rooms_scale.png")

    with open("/workspace/artifacts/conflux_results.json", "w") as f:
        json.dump({"simulation": result, "scaling_times_ms": list(zip(room_counts, times)),
                   "scaling_merges": list(zip(room_counts, merges))}, f, indent=2)
    print("Saved results JSON")

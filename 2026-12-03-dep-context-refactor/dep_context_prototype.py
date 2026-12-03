#!/usr/bin/env python3
"""
Prototype: Dependency-tree context gathering for non-agentic AI refactoring.
Inspired by Taelin's refactor.ts workflow (VictorTaelin/AI-scripts).

Claims from source tweet (https://x.com/VictorTaelin/status/1990907502385340526):
- Combines current file + recursive imports into prompt.
- Fast model omits irrelevant files to reduce context rot.
- Slow model emits <write/> and <patch/> (block-based).
- Covers ~90% of cases, ~10x faster than full agent loops.
"""

import os
import re
import json
from pathlib import Path
from typing import Dict, Set, List

# Synthetic mini-codebase for demo
SYNTHETIC_CODEBASE = {
    "main.py": '''import utils
import models
import data_loader

def run():
    data = data_loader.load()
    model = models.train(data)
    utils.log(model.score)
    # TODO: move logging to separate file and add validation

if __name__ == "__main__":
    run()
''',
    "utils.py": '''def log(msg):
    print(f"[LOG] {msg}")

def validate(data):
    return len(data) > 0
''',
    "models.py": '''import numpy as np
from utils import validate

def train(data):
    if not validate(data):
        raise ValueError("bad data")
    # fake training
    return type("Model", (), {"score": 0.95})()
''',
    "data_loader.py": '''import os
def load():
    return [1, 2, 3, 4, 5]
''',
    "irrelevant.py": '''# This file is never imported by main
def unused():
    return "noise" * 1000
''',
    "config.py": '''DEBUG = True
MAX_EPOCHS = 100
'''
}

def setup_codebase(base: Path):
    base.mkdir(exist_ok=True)
    for name, content in SYNTHETIC_CODEBASE.items():
        (base / name).write_text(content)

def parse_imports(file_path: Path) -> Set[str]:
    """Very simple import parser for the synthetic Python files."""
    content = file_path.read_text()
    imports = set()
    for line in content.splitlines():
        m = re.match(r'^(?:import|from)\s+([\w.]+)', line.strip())
        if m:
            mod = m.group(1).split('.')[0]
            if (file_path.parent / f"{mod}.py").exists():
                imports.add(f"{mod}.py")
    return imports

def build_dependency_tree(entry: Path, base: Path) -> Dict[str, Set[str]]:
    """Recursive import graph from entry file."""
    graph = {}
    visited = set()

    def recurse(f: Path):
        rel = f.name
        if rel in visited:
            return
        visited.add(rel)
        deps = parse_imports(f)
        graph[rel] = deps
        for d in deps:
            recurse(base / d)

    recurse(entry)
    return graph

def collect_context(graph: Dict[str, Set[str]], entry: str) -> List[str]:
    """All reachable files from entry."""
    reachable = set()
    stack = [entry]
    while stack:
        cur = stack.pop()
        if cur in reachable:
            continue
        reachable.add(cur)
        stack.extend(graph.get(cur, []))
    return sorted(reachable)

def estimate_tokens(text: str) -> int:
    """Rough: 4 chars ≈ 1 token."""
    return max(1, len(text) // 4)

def simulate_omit_irrelevant(files: List[str], base: Path, task_keywords: List[str]) -> List[str]:
    """Naive filter: keep files whose content has task keywords or is entry."""
    kept = []
    for f in files:
        content = (base / f).read_text().lower()
        if f == "main.py" or any(kw in content for kw in task_keywords):
            kept.append(f)
    return kept

def main():
    base = Path("/tmp/synth_codebase")
    setup_codebase(base)
    entry = base / "main.py"

    graph = build_dependency_tree(entry, base)
    full_repo_files = list(SYNTHETIC_CODEBASE.keys())
    dep_files = collect_context(graph, "main.py")
    task_keywords = ["log", "valid", "score", "train"]
    filtered_files = simulate_omit_irrelevant(dep_files, base, task_keywords)

    def total_tokens(file_list):
        return sum(estimate_tokens((base / f).read_text()) for f in file_list)

    results = {
        "full_repo_files": len(full_repo_files),
        "full_repo_tokens": total_tokens(full_repo_files),
        "dep_only_files": len(dep_files),
        "dep_only_tokens": total_tokens(dep_files),
        "filtered_files": len(filtered_files),
        "filtered_tokens": total_tokens(filtered_files),
        "reduction_vs_full": round(1 - total_tokens(filtered_files)/total_tokens(full_repo_files), 3),
        "reduction_vs_dep": round(1 - total_tokens(filtered_files)/total_tokens(dep_files), 3),
        "graph": {k: list(v) for k, v in graph.items()},
        "dep_files": dep_files,
        "filtered_files": filtered_files
    }

    print(json.dumps(results, indent=2))

    # Simple block-patch simulation
    print("\n--- Block patch demo ---")
    main_content = (base / "main.py").read_text()
    blocks = [b for b in main_content.split('\n\n') if b.strip()]
    print(f"Main has {len(blocks)} blocks")
    # Simulate AI saying: patch last block
    new_block = '''def run():
    data = data_loader.load()
    if not utils.validate(data):
        raise ValueError("invalid")
    model = models.train(data)
    utils.log(f"score={model.score}")
'''
    print("Applied simulated patch to run() block.")

    out_dir = Path("/workspace/artifacts/2026-12-03-dep-context-refactor")
    (out_dir / "results.json").write_text(json.dumps(results, indent=2))
    print(f"\nResults written to {out_dir / 'results.json'}")

if __name__ == "__main__":
    main()

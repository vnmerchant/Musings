#!/usr/bin/env python3
"""
tmux-llm-sessions prototype
Simulates an LLM agent starting a long-running build in a detached "session"
(using subprocess + named log), then polling for progress without consuming
tokens continuously. Compares against a plain background process that
"dies" on simulated detach.

Inspired by https://x.com/badlogicgames/status/1991455255653962034
"""

import subprocess
import time
import os
import json
from pathlib import Path

ARTIFACTS = Path("/workspace/artifacts")
ARTIFACTS.mkdir(exist_ok=True)
LOG_DIR = ARTIFACTS / "tmux_sim_logs"
LOG_DIR.mkdir(exist_ok=True)

def simulate_long_build(session_name: str, duration_sec: int = 30, step: int = 2):
    """Simulate a long build that writes progress to a log file."""
    log_path = LOG_DIR / f"{session_name}.log"
    # In real life this would be: tmux new-session -d -s {session_name} 'long_command > log'
    # Here we spawn a subprocess that writes progress.
    cmd = [
        "python3", "-c",
        f"""
import time
with open(r'{log_path}', 'w') as f:
    for i in range(0, {duration_sec}, {step}):
        f.write(f'progress {{i}}/{duration_sec}s\\n')
        f.flush()
        time.sleep({step})
    f.write('BUILD COMPLETE\\n')
"""
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc, log_path

def poll_session(log_path: Path, max_polls: int = 20, interval: float = 3.0):
    """Agent-style: sleep and check in periodically. Returns list of (time, status)."""
    checks = []
    start = time.time()
    for i in range(max_polls):
        time.sleep(interval)
        elapsed = time.time() - start
        if not log_path.exists():
            status = "missing"
        else:
            content = log_path.read_text()
            if "BUILD COMPLETE" in content:
                status = "complete"
            else:
                lines = content.strip().splitlines()
                status = lines[-1] if lines else "empty"
        checks.append({"poll": i+1, "elapsed_s": round(elapsed, 1), "status": status})
        if status == "complete":
            break
    return checks

def plain_subprocess_dies_on_detach():
    """Simulate that a plain background process dies when 'client' detaches (parent dies)."""
    # Just show the difference conceptually
    return {
        "plain_bg": "dies when parent terminal closes / SSH drops",
        "tmux_session": "survives detach; agent can reattach or poll log"
    }

def main():
    session = "sim-build-42"
    print(f"Starting simulated long build in session '{session}'...")
    proc, log_path = simulate_long_build(session, duration_sec=20, step=2)
    
    print("Agent detaches and polls every 3s (no continuous token burn)...")
    checks = poll_session(log_path, max_polls=15, interval=3.0)
    
    proc.wait()
    
    results = {
        "session": session,
        "log": str(log_path),
        "checks": checks,
        "final_status": checks[-1]["status"] if checks else "none",
        "comparison": plain_subprocess_dies_on_detach(),
        "sources": [
            "https://x.com/badlogicgames/status/1991455255653962034",
            "https://tmux.app/doc/claude-code-tmux/",
            "https://dev.to/nora_podium/claude-code-and-codex-in-tmux-how-to-keep-agents-running-after-you-close-the-laptop-and-when-tmux-1ki9"
        ]
    }
    
    out_path = ARTIFACTS / "tmux_poll_results.json"
    out_path.write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))
    print(f"Results saved to {out_path}")
    
    # Also write a simple text summary for the visual
    summary = ARTIFACTS / "tmux_experiment_summary.txt"
    summary.write_text(
        f"Session: {session}\n"
        f"Polls: {len(checks)}\n"
        f"Final: {results['final_status']}\n"
        f"Elapsed to complete: {checks[-1]['elapsed_s'] if checks else 'N/A'}s\n"
    )

if __name__ == "__main__":
    main()

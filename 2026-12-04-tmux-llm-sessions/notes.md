# Daily experiment: tmux + LLM agents for long builds (2026-12-04)

## Source tweet
https://x.com/badlogicgames/status/1991455255653962034

**Claim**: tmux lets an LLM agent start a long-running process (e.g. a build), detach, and later attach to co-debug or inspect. The agent can sleep and check in every few minutes without burning tokens continuously. Claude Code’s background bash does not offer the same attachability.

## Experiment
Prototype (Python, no real tmux required in this sandbox) that:
1. Spawns a long-running “build” that writes progress to a log file (stand-in for `tmux new-session -d -s name command`).
2. “Detaches” and polls the log every 3 seconds (agent sleep + check-in pattern).
3. Detects completion and records the check timeline.

### Results (this run)
- Simulated build duration: 20 s
- Agent polls: 7
- Completed after ~21 s of wall time (including poll intervals)
- Final status: complete

See `tmux_poll_results.json` and `tmux_poll_progress.png`.

### Comparison
| Approach | Survives terminal close / SSH drop? | Agent can re-attach / inspect full history? | Continuous token cost while waiting? |
|----------|--------------------------------------|---------------------------------------------|--------------------------------------|
| Plain background subprocess | No | No | N/A |
| tmux session + periodic poll | Yes | Yes (attach or capture-pane) | Low (only on check-in) |
| Claude Code `--bg` (per docs) | Yes (on same machine) | Limited attach | Low |

## Key facts & sources
- tmux sessions survive client detach and SSH drops; the process keeps running under the tmux server.  
  Source: https://tmux.app/doc/claude-code-tmux/ , https://dev.to/nora_podium/claude-code-and-codex-in-tmux-how-to-keep-agents-running-after-you-close-the-laptop-and-when-tmux-1ki9
- Recommended pattern: one named tmux session per task, often paired with a git worktree.  
  Source: https://learn.webterm.app/en/articles/claude-code-tmux , https://oyren.ai/blog/tmux-ai-coding-agents
- Claude Code has its own background sessions (`claude --bg`, `claude attach`) that also survive terminal close, but the original tweet notes they do not give the same interactive attach experience for co-debugging a long build.  
  Source: https://tmux.app/doc/claude-code-tmux/
- Agent-style polling (sleep + check) avoids continuous token burn while the build runs.  
  Source: original tweet + common practice described in the articles above.
- Tools such as tmux-ide, Claude Squad, and status plugins exist to surface which agent needs input.  
  Source: https://tmux-ide.com/ , https://runpane.com/tmux-agent-managers

## Insights
- For unattended long builds or test suites, tmux (or an equivalent persistent session) is still the simplest way for a human or another agent to jump in mid-run and co-debug.
- The “sleep and check every few minutes” pattern keeps token cost near zero while the process is running; the only LLM calls happen on status checks or when intervention is required.
- Combining tmux with git worktrees gives isolation so multiple agents do not collide on the same checkout.
- Limitation: tmux does not keep a laptop awake. The host must stay powered.

## Visuals
- `tmux_poll_progress.png` – timeline of agent check-ins vs build progress
- `flow_diagram.jpg` – conceptual detach + low-token polling diagram

## Files
- `tmux_llm_prototype.py` – the simulation
- `tmux_poll_results.json` – raw check data
- `notes.md` – this file

Pool source: private GitHub repo `vnmerchant/grok-automation-data` (liked_ids parts).  
Avoided recent Musings topics: openmotion, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl, typechecking, prise-efficiency, dep-context-refactor, mrav-cpu-hermetic.

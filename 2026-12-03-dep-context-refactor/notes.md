# Dependency-Tree Context for Non-Agentic Refactoring

**Date:** 2026-12-03  
**Source tweet:** https://x.com/VictorTaelin/status/1990907502385340526  
**Author:** Taelin (@VictorTaelin)  
**Related repo:** https://github.com/VictorTaelin/AI-scripts (refactor tool)

## Claim from source
> “this will call the refactor.ts script, which will combine: the current file I'm editing + all files imported by it, recursively into a single prompt  
> then, a faster model is called to omit irrelevant files this is meant to clean up context rot...  
> finally, a slower model is called to perform the requested refactor, by emitting a series of <write/> and <patch/> commands.  
> no interactive loop, just a quick request/response turn  
> this covers 90% of the cases I'd use Codex etc. for, except it is easily 10x faster.”

(Source: tweet above; see also demo video in thread.)

Additional notes from author replies:
- Block-based patching preferred over search/replace (https://x.com/VictorTaelin/status/1991125500341686605 related discussion).
- Automatic import parsing avoids AI latency for file selection.

## Experiment
Prototype in Python (`dep_context_prototype.py`) that:
1. Builds a recursive import graph from an entry file (simple regex parser).
2. Collects the dependency-reachable context.
3. Simulates a fast “omit irrelevant” filter using keyword overlap with the task.
4. Estimates token reduction (chars/4 heuristic).
5. Demonstrates block-level patch application idea.

### Results (synthetic 6-file codebase)
- Full repo: 6 files / ~169 tokens
- Dep-tree only: 4 files / ~143 tokens
- Keyword-filtered: 3 files / ~131 tokens
- Reduction vs full: **22.5%**
- Reduction vs dep-only: **8.4%**

In larger real codebases the relative gain is typically much higher because most files are not in the transitive import closure of the entry point.

### Insights
- Dependency-tree collection is a cheap, deterministic way to shrink context before any model call.
- A second cheap model (or even simple heuristics) can further prune; the original claim is that this mitigates “context rot.”
- Non-interactive, single-turn patching trades flexibility for speed and predictability — useful when the user is actively looking at the screen.
- Block-based edits (id + new content) are simpler for the model than line-number or search/replace formats.

## Visual
`context_reduction.png` — bar chart of token counts across the three strategies.

## Sources
- Original tweet: https://x.com/VictorTaelin/status/1990907502385340526
- AI-scripts repo: https://github.com/VictorTaelin/AI-scripts
- README description of “refactor — context-aware code refactoring with smart compaction”

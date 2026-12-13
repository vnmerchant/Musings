# Agent Secrets Proxy / Token Virtualization Experiment

**Date:** 2026-12-13  
**Source tweet:** https://x.com/copyconstruct/status/2113810323954430155  
**Pool:** private GitHub repo vnmerchant/grok-automation-data (397 IDs)  
**Selected ID:** 2113810323954430155 (start index 47 from day-of-year 347)  
**Avoided recent Musings topics:** openmotion, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl, prise-efficiency, dep-context-refactor, tmux-llm-sessions, bm25-ranking, virtual-width-networks, bpf-gpu-kernel-loop, adamc-corrected-weight-decay, agent-log-event-sourcing, aic-adaptive-compression, hunch-embedding-distill, postgres-index-usage, mrav-cpu-hermetic

## Source Claim

Cindy Sridharan (@copyconstruct) quoted a question about giving secrets/passwords to agents without exposing them to the upstream provider, and noted Google’s approach:

> Didn’t Google just blog about how they solve this today? https://cloud.google.com/blog/topics/ai-infrastructure/agent-compute-engine-deep-dive  
> Secrets are kept entirely out of the agent sandbox. A security proxy injects credentials when needed.  
> The “secure proxy” route to secure agent infra and secrets seems to be a popular pattern.

## Key Facts from Sources

- **Zero-secrets architecture** (Google Agent Compute Engine deep dive, 2026-10-22): Guest environments hold zero persistent secrets, OAuth refresh tokens, or cloud service account keys. Long-lived user credentials remain entirely off-host and are dynamically swapped on the fly by the Gemini platform Agent Gateway after validating session mTLS identity and egress policy. [https://cloud.google.com/blog/topics/ai-infrastructure/agent-compute-engine-deep-dive](https://cloud.google.com/blog/topics/ai-infrastructure/agent-compute-engine-deep-dive)

- Design rule: “Assume an attacker controls everything inside the sandbox, and make sure they find nothing there to use.” No security tokens are ever injected into the sandbox. [same source]

- Agent Gateway performs credential injection after policy checks. MicroVMs lack standard network interfaces; all traffic traverses a mediated proxy. [same source, InfoQ summary https://www.infoq.com/news/2026/11/google-agent-compute-engine/]

- Secure Web Proxy can be deployed as an Agent Gateway for policy enforcement, identity, and content guardrails on outbound traffic from AI agents. [https://docs.cloud.google.com/secure-web-proxy/docs/deploy-swp-as-agent-gateway]

## Experiment

Toy Python prototype (`agent_secrets_proxy.py`) of token virtualization + secure proxy:

- Agent sandbox only ever sees opaque handles (`vault:stripe_live_ro`).
- Proxy intercepts requests, applies domain pinning + method allowlist, injects real secret from vault, optionally scrubs response bodies for secret fragments.
- Ablations: no controls, scrub only, pinning only, full (scrub + pinning).
- 200 requests/config (≈70% legitimate, 30% malicious domain/method/handle mismatches). Simulated 30% response echo rate for leak testing.

### Results (see results.json)

| Config                  | Legit success | Malicious blocked | Leaks detected | Injected | Blocked |
|-------------------------|---------------|-------------------|----------------|----------|---------|
| baseline_no_scrub_no_pin| 137          | 0                | 53            | 200     | 0      |
| scrub_only             | 138          | 0                | 0             | 200     | 0      |
| pinning_only           | 137          | 63               | 43            | 137     | 63     |
| full_proxy             | 137          | 63               | 0             | 137     | 63     |

Full proxy blocks all tested malicious exfiltration attempts and eliminates secret leaks into the agent’s context window. Pinning alone stops bad destinations but does not prevent echo leaks; scrubbing alone stops leaks but allows SSRF-style calls.

## Insights

1. Token handles + out-of-band injection keeps the sandbox free of stealable credentials even under full compromise (matches Google’s “nothing there to use” rule).
2. Domain/method pinning is essential against prompt-injection-driven SSRF; response scrubbing closes the echo channel back into the next model turn.
3. The three-layer pattern from the thread (virtualization, destination pinning, out-of-band scrubbing) is sufficient for a production-grade boundary in this toy setting.
4. Latency overhead in the prototype is negligible; real deployments would add mTLS, policy evaluation, and network hops (Agent Gateway).

## Visuals

- `results_plot.png` — ablation bar chart (local artifact)
- Architecture diagram generated separately

## Files

- `agent_secrets_proxy.py` — runnable prototype
- `plot_results.py` — chart generator
- `results.json` — raw numbers
- `notes.md` — this file

All facts sourced. No likes ID pool pushed.

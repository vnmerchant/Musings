import json
import matplotlib.pyplot as plt
import numpy as np

with open("/workspace/artifacts/2026-12-13-agent-secrets-proxy/results.json") as f:
    data = json.load(f)

configs = list(data.keys())
legit = [data[c]["legit_success"] for c in configs]
blocked = [data[c]["malicious_blocked"] for c in configs]
leaks = [data[c]["leaks_detected"] for c in configs]

x = np.arange(len(configs))
width = 0.25

fig, ax = plt.subplots(figsize=(10, 6))
ax.bar(x - width, legit, width, label="Legit success", color="#4CAF50")
ax.bar(x, blocked, width, label="Malicious blocked", color="#FF9800")
ax.bar(x + width, leaks, width, label="Leaks detected", color="#F44336")

ax.set_xlabel("Configuration")
ax.set_ylabel("Count (out of ~200 requests)")
ax.set_title("Agent Secrets Proxy Ablation: Legit / Blocked / Leaks")
ax.set_xticks(x)
ax.set_xticklabels([c.replace("_", "\n") for c in configs], rotation=0, ha="center")
ax.legend()
ax.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig("/workspace/artifacts/2026-12-13-agent-secrets-proxy/results_plot.png", dpi=150)
print("Plot saved")

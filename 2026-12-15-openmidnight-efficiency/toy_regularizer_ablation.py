"""
Toy ablation: KDE-style spreading regularizer vs KoLeo-style vs none
on synthetic clustered embeddings (pathology-like tissue types).
Illustrates why diversity regularizers matter for data-efficient SSL.
Sources for real models: Sophont OpenMidnight blog https://sophont.med/blog/openmidnight
Kaiko Midnight: https://arxiv.org/abs/2504.05186
"""
import numpy as np
import json

np.random.seed(42)

def generate_synthetic_data(n_samples=400, n_clusters=4, dim=16, noise=0.4):
    centers = np.random.randn(n_clusters, dim) * 2.5
    labels = np.random.randint(0, n_clusters, n_samples)
    X = centers[labels] + np.random.randn(n_samples, dim) * noise
    return X, labels

def train_embeddings(X, labels, reg_type='none', reg_weight=0.15, steps=80, lr=0.08, dim=8):
    n, d = X.shape
    W = np.random.randn(d, dim) * 0.05
    n_classes = int(labels.max() + 1)
    probe = np.random.randn(dim, n_classes) * 0.05
    
    for step in range(steps):
        emb = X @ W
        logits = emb @ probe
        exp_l = np.exp(logits - logits.max(1, keepdims=True))
        probs = exp_l / (exp_l.sum(1, keepdims=True) + 1e-8)
        dlogits = probs.copy()
        dlogits[np.arange(n), labels] -= 1.0
        dlogits /= n
        dprobe = emb.T @ dlogits
        demb = dlogits @ probe.T
        
        if reg_type == 'koleo':
            # subsample for speed
            idx = np.random.choice(n, min(100, n), replace=False)
            e = emb[idx]
            dists = np.sqrt(((e[:, None] - e[None, :]) ** 2).sum(-1) + 1e-8)
            np.fill_diagonal(dists, np.inf)
            nearest = dists.argmin(1)
            for ii, i in enumerate(idx):
                j = idx[nearest[ii]]
                direction = emb[i] - emb[j]
                norm = np.linalg.norm(direction) + 1e-8
                demb[i] += reg_weight * 0.05 * direction / norm
        elif reg_type == 'kde':
            idx = np.random.choice(n, min(80, n), replace=False)
            e = emb[idx]
            diffs = e[:, None] - e[None, :]
            sq = (diffs ** 2).sum(-1)
            kernels = np.exp(-sq / 2.0)
            np.fill_diagonal(kernels, 0)
            for ii, i in enumerate(idx):
                weighted = (kernels[ii, :, None] * diffs[ii]).sum(0)
                demb[i] += reg_weight * 0.03 * weighted
        
        probe -= lr * dprobe
        demb_w = X.T @ demb
        W -= lr * demb_w
    
    emb = X @ W
    logits = emb @ probe
    preds = logits.argmax(1)
    acc = float((preds == labels).mean())
    # diversity on subsample
    idx = np.random.choice(n, min(150, n), replace=False)
    e = emb[idx]
    dists = np.sqrt(((e[:, None] - e[None, :]) ** 2).sum(-1) + 1e-8)
    np.fill_diagonal(dists, np.inf)
    diversity = float(dists.min(1).mean())
    return {'acc': acc, 'diversity_min_dist': diversity, 'reg_type': reg_type}

X, labels = generate_synthetic_data()
results = {}
for rt in ['none', 'koleo', 'kde']:
    results[rt] = train_embeddings(X, labels, reg_type=rt)
    print(rt, results[rt])

with open('toy_results.json', 'w') as f:
    json.dump({
        'description': 'Toy linear projection + probe on synthetic 4-cluster data. KDE and KoLeo approximations encourage embedding spreading.',
        'note': 'Simplified gradients; not the exact DINOv2 implementations. For illustration of diversity effects.',
        'results': results,
        'sources': [
            'https://sophont.med/blog/openmidnight',
            'https://arxiv.org/abs/2504.05186',
            'https://arxiv.org/abs/2611.00064'
        ]
    }, f, indent=2)
print('Saved toy_results.json')

import numpy as np
import matplotlib.pyplot as plt
import json

"""
Toy experiment: Functions as Vectors
Discretized L2[0, 2π] inner product, projection onto single function and Fourier basis.
Based on the perspective in Max Slater's "Functions are Vectors".
https://thenumb.at/Functions-are-Vectors/
"""

# Discretize [0, 2π]
N = 512
x = np.linspace(0, 2*np.pi, N, endpoint=False)
dx = x[1] - x[0]

def f(t):
    return np.sin(t) + 0.3 * np.sin(3*t) + 0.1 * np.cos(5*t)

def g(t):
    return np.cos(2*t)

fv = f(x)
gv = g(x)

# Inner product ⟨f, g⟩ ≈ ∑ f_i g_i Δx
inner = np.sum(fv * gv) * dx

# Norms
norm_f = np.sqrt(np.sum(fv**2) * dx)
norm_g = np.sqrt(np.sum(gv**2) * dx)

# Projection onto g
proj_coeff = inner / (norm_g**2)
proj = proj_coeff * gv
residual = fv - proj
residual_norm = np.sqrt(np.sum(residual**2) * dx)

# Fourier basis up to K=5
K = 5
basis_list = [np.ones_like(x)]
for k in range(1, K+1):
    basis_list.append(np.sin(k * x))
    basis_list.append(np.cos(k * x))
basis = np.stack(basis_list, axis=1)

# Least-squares projection
coeffs, _, _, _ = np.linalg.lstsq(basis, fv, rcond=None)
proj_fourier = basis @ coeffs
residual_fourier = fv - proj_fourier
res_norm_f = np.sqrt(np.sum(residual_fourier**2) * dx)

# Plot
plt.figure(figsize=(10, 6))
plt.plot(x, fv, label='f(x) = sin(x)+0.3sin(3x)+0.1cos(5x)', linewidth=2)
plt.plot(x, proj_fourier, '--', label='Projection onto Fourier ≤5', linewidth=1.5)
plt.plot(x, residual_fourier, ':', label='Residual', alpha=0.7)
plt.xlabel('x')
plt.ylabel('value')
plt.title('Functions as Vectors: Fourier Projection in Discretized L²[0,2π]')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('fourier_projection.png', dpi=150)

results = {
    "N": N,
    "dx": float(dx),
    "inner_product_approx": float(inner),
    "norm_f": float(norm_f),
    "norm_g": float(norm_g),
    "proj_coeff_on_g": float(proj_coeff),
    "residual_norm_on_g": float(residual_norm),
    "fourier_K": K,
    "fourier_residual_norm": float(res_norm_f),
    "fourier_coeffs": [float(c) for c in coeffs]
}

with open('results.json', 'w') as f:
    json.dump(results, f, indent=2)

print(json.dumps(results, indent=2))
print("Experiment complete. Plot saved as fourier_projection.png")

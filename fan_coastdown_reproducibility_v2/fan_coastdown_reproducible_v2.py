"""
Reproducible simulation package for:
Comparative Analysis of Equivalent Resistive Torque Models
on the Rotational Deceleration of a Household Electric Fan.

Dependencies:
    numpy
    pandas
    matplotlib

Run:
    python fan_coastdown_reproducible.py

All parameters in this study are dimensionless exploratory scenarios.
They are not measured or identified physical parameters of the fan.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Simpan seluruh output relatif terhadap lokasi script.
# Dengan demikian, script tetap berjalan jika dipindahkan ke folder proyek lain.
ROOT = Path(__file__).resolve().parent
FIG_DIR = ROOT / "figures"
DATA_DIR = ROOT / "data"
FIG_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

X_TOL = 0.01
Q_VALUES = [0.0, 0.25, 0.50, 0.75, 1.0]
SENSITIVITY_FACTORS = [0.5, 1.0, 1.5]

def response_q(u, q):
    """Normalized response for common-initial-slope comparison."""
    if not 0.0 <= q <= 1.0:
        raise ValueError("q must be within the interval [0, 1].")
    u = np.asarray(u, dtype=float)
    if np.any(u < 0):
        raise ValueError("Normalized time u must be nonnegative.")
    if np.isclose(q, 0.0):
        return np.exp(-u)
    if np.isclose(q, 1.0):
        return 1.0 / (1.0 + u)
    a = 1.0 - q
    e = np.exp(-a * u)
    return a * e / (a + q * (1.0 - e))

def acceleration_q(u, q):
    x = response_q(u, q)
    return -(1.0 - q) * x - q * x**2

def threshold_q(q, r=X_TOL):
    """Analytical time at which the normalized response reaches r."""
    if not 0.0 <= q <= 1.0:
        raise ValueError("q must be within the interval [0, 1].")
    if not 0.0 < r < 1.0:
        raise ValueError("Threshold ratio r must be between 0 and 1.")
    if np.isclose(q, 0.0):
        return -np.log(r)
    if np.isclose(q, 1.0):
        return 1.0 / r - 1.0
    a = 1.0 - q
    e = r * (a + q) / (a + q * r)
    return -np.log(e) / a

def response_bg(s, beta, gamma):
    """Solution of dx/ds = -beta*x - gamma*x^2, x(0)=1."""
    s = np.asarray(s, dtype=float)
    if np.any(s < 0):
        raise ValueError("Normalized time s must be nonnegative.")
    if beta < 0 or gamma < 0 or (beta == 0 and gamma == 0):
        raise ValueError("beta and gamma must be nonnegative and not both zero.")
    if np.isclose(gamma, 0.0):
        return np.exp(-beta * s)
    if np.isclose(beta, 0.0):
        return 1.0 / (1.0 + gamma * s)
    e = np.exp(-beta * s)
    return beta * e / (beta + gamma * (1.0 - e))

def acceleration_bg(s, beta, gamma):
    x = response_bg(s, beta, gamma)
    return -beta*x - gamma*x**2

def threshold_bg(beta, gamma, r=X_TOL):
    """Analytical time at which the normalized response reaches r."""
    if not 0.0 < r < 1.0:
        raise ValueError("Threshold ratio r must be between 0 and 1.")
    if beta < 0 or gamma < 0 or (beta == 0 and gamma == 0):
        raise ValueError("beta and gamma must be nonnegative and not both zero.")
    if np.isclose(gamma, 0.0):
        return -np.log(r) / beta
    if np.isclose(beta, 0.0):
        return (1.0 / r - 1.0) / gamma
    e = r * (beta + gamma) / (beta + gamma*r)
    return -np.log(e) / beta

def save_figures():
    # Figure 1: first normalized comparison (reproduced from equations in Python)
    u = np.linspace(0, 12, 1201)
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    for q in Q_VALUES:
        if q == 0:
            label = "Linear (q=0)"
        elif q == 1:
            label = "Quadratic (q=1)"
        else:
            label = f"Combined (q={q:.2f})"
        ax.plot(u, response_q(u, q), linewidth=2, label=label)
    ax.axhline(X_TOL, color="black", linestyle="--", linewidth=1.2,
               label="Threshold (1%)")
    ax.set(xlabel="Normalized time, u",
           ylabel="Normalized angular velocity, x = ω/ω₀",
           title="Comparison of Normalized Angular Velocity Responses",
           xlim=(0, 12), ylim=(0, 1.03))
    ax.grid(True, alpha=0.28)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "figure_1_velocity_model_comparison.png", dpi=300)
    plt.close(fig)

    # Figure 2: normalized angular acceleration
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    for q in Q_VALUES:
        label = "Linear (q=0)" if q == 0 else (
            "Quadratic (q=1)" if q == 1 else f"Combined (q={q:.2f})")
        ax.plot(u, acceleration_q(u, q), linewidth=2, label=label)
    ax.set(xlabel="Normalized time, u",
           ylabel="Normalized angular acceleration, dx/du",
           title="Comparison of Normalized Angular Deceleration",
           xlim=(0, 12))
    ax.grid(True, alpha=0.28)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "figure_2_acceleration_comparison.png", dpi=300)
    plt.close(fig)

    # Figure 3: sensitivity panels
    s = np.linspace(0, 12, 1201)
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    for f in SENSITIVITY_FACTORS:
        axes[0, 0].plot(s, response_bg(s, f, 0), label=f"β={f:.1f}")
        axes[0, 1].plot(s, response_bg(s, 0, f), label=f"γ={f:.1f}")
        axes[1, 0].plot(s, response_bg(s, f, 1), label=f"β={f:.1f}, γ=1")
        axes[1, 1].plot(s, response_bg(s, 1, f), label=f"β=1, γ={f:.1f}")
    titles = [
        "Linear-only: varying β (γ=0)",
        "Quadratic-only: varying γ (β=0)",
        "Combined: varying β (γ=1)",
        "Combined: varying γ (β=1)"
    ]
    for ax, title in zip(axes.flat, titles):
        ax.axhline(X_TOL, color="black", linestyle="--", linewidth=1)
        ax.set_title(title)
        ax.set_xlabel("Normalized time, s")
        ax.set_ylabel("Normalized angular velocity, x")
        ax.grid(True, alpha=0.25)
        ax.legend()
    fig.suptitle("Sensitivity of Coast-Down Response to Resistive-Torque Coefficients")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "figure_3_parameter_sensitivity.png", dpi=300)
    plt.close(fig)

    # Figure 4: threshold-time comparison across all sensitivity scenarios
    rows = []
    for f in SENSITIVITY_FACTORS:
        rows.append((f"Linear β={f:.1f}", threshold_bg(f, 0)))
    for f in SENSITIVITY_FACTORS:
        rows.append((f"Quadratic γ={f:.1f}", threshold_bg(0, f)))
    for f in SENSITIVITY_FACTORS:
        rows.append((f"Combined β={f:.1f}, γ=1", threshold_bg(f, 1)))
    for f in SENSITIVITY_FACTORS:
        rows.append((f"Combined β=1, γ={f:.1f}", threshold_bg(1, f)))
    labels, values = zip(*rows)
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.bar(range(len(values)), values)
    ax.set_xticks(range(len(values)))
    ax.set_xticklabels(labels, rotation=55, ha="right")
    ax.set_ylabel("Normalized threshold time, s_tol")
    ax.set_title("Time to Reach 1% of Initial Angular Velocity")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "figure_4_threshold_time.png", dpi=300)
    plt.close(fig)

def export_data():
    # Initial model comparison dataset
    u = np.linspace(0, 12, 1201)
    data = {"u": u}
    for q in Q_VALUES:
        data[f"x_q_{q:.2f}"] = response_q(u, q)
        data[f"dxdu_q_{q:.2f}"] = acceleration_q(u, q)
    pd.DataFrame(data).to_csv(DATA_DIR / "model_comparison_curves.csv", index=False)

    q_rows = []
    for q in Q_VALUES:
        q_rows.append({
            "model_fraction_q": q,
            "threshold_x": X_TOL,
            "normalized_threshold_time_u": threshold_q(q),
            "initial_normalized_acceleration": -1.0
        })
    pd.DataFrame(q_rows).to_csv(DATA_DIR / "model_comparison_thresholds.csv", index=False)

    # Coefficient sensitivity curves and threshold table
    s = np.linspace(0, 12, 1201)
    curves = {"s": s}
    rows = []
    for f in SENSITIVITY_FACTORS:
        curves[f"linear_beta_{f:.1f}"] = response_bg(s, f, 0)
        rows.append(("Linear", f, 0.0, threshold_bg(f, 0)))
        curves[f"quadratic_gamma_{f:.1f}"] = response_bg(s, 0, f)
        rows.append(("Quadratic", 0.0, f, threshold_bg(0, f)))
        curves[f"combined_beta_{f:.1f}_gamma_1.0"] = response_bg(s, f, 1.0)
        rows.append(("Combined_beta_varied", f, 1.0, threshold_bg(f, 1.0)))
        curves[f"combined_beta_1.0_gamma_{f:.1f}"] = response_bg(s, 1.0, f)
        rows.append(("Combined_gamma_varied", 1.0, f, threshold_bg(1.0, f)))
    pd.DataFrame(curves).to_csv(DATA_DIR / "coefficient_sensitivity_curves.csv", index=False)
    pd.DataFrame(rows, columns=["scenario", "beta", "gamma", "normalized_threshold_time_s"]).to_csv(
        DATA_DIR / "coefficient_sensitivity_thresholds.csv", index=False)

def main():
    export_data()
    save_figures()
    print("Simulation outputs generated.")
    print(f"Figures: {FIG_DIR}")
    print(f"Data: {DATA_DIR}")
    print("Note: dimensionless scenarios are exploratory, not measured fan parameters.")

if __name__ == "__main__":
    main()

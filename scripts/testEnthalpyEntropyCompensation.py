#!/usr/bin/env python3
"""
Krug test for statistical (spurious) enthalpy-entropy compensation.

Each run is described by ln(n) = ln(n0) - dG / (k_B T), where dG comes from the
slope and ln(n0) from the intercept at 1/T = 0. Because that intercept is a long
extrapolation, the errors of both estimates are almost perfectly correlated, so
a line with slope 1 / (k_B T_hm) in (dG, ln n0) space proves nothing.

Following Krug, Hunter and Grieger, the fit is centered on the mean inverse
temperature <1/T> = 1 / T_hm:

    ln(n) = ln(n_hm) - dG / k_B * (1/T - 1/T_hm),
    ln(n_hm) = ln(n0) - dG / (k_B T_hm)

The estimates of dG and ln(n_hm) have uncorrelated errors. A correlation between
them across runs is therefore not a fitting artifact.

In Krug's notation, dG plays the role of the activation enthalpy, ln(n0) that of
the entropy, and ln(n_hm) that of the free energy at T_hm (up to sign and units).

One T_hm is shared by all runs, since ln(n_hm) must refer to the same temperature
to be comparable. The errors of a run are exactly uncorrelated only if its own
<1/T> equals the shared one, so the remaining error covariance is also reported.

Run with --show to open the figure.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from scipy import stats

from analysis.data_loader import load_overview_file
from config.constants import K_B, COLOR_ORANGE, COLOR_BLUE
from config.paths import set_output_dir, get_output_dir
from plotting.prl_style import setup_prl_style, FIG_WIDTH, MARKER_SIZE

OVERVIEW_FILE = Path("/home/nicholas/Mpempa Videos/Messungen Jufo 2025 Temp Ramp/file_overview.csv")
OUTPUT_DIR = Path("/home/nicholas/Mpempa Videos/Messungen Jufo 2025 Temp Ramp/analysis_ouput")
FIGURE_NAME = "compensation_test.pdf"

CONFIDENCE = 0.95
ALPHA = 0.05
DELTA_G_UNIT = 1e-18  # Delta G axis is shown in units of 1e-18 J
T_H_THRESHOLD_K = 323.15  # 50 degC: separates T_h = 70 degC from T_h = 30 degC


def fit_centered(temperature, rate, inverse_t_ref):
    """
    Fit ln(rate) against 1/T - inverse_t_ref.

    Returns:
        (dG [J], ln(n_hm)) and their 2x2 covariance matrix.
    """
    slope_intercept, cov = np.polyfit(
        1 / temperature - inverse_t_ref, np.log(rate), 1, cov=True
    )
    to_physical = np.diag([-K_B, 1.0])
    return to_physical @ slope_intercept, to_physical @ cov @ to_physical.T


def confidence_ellipse(center, cov, n_points):
    """Joint confidence region of a two-parameter linear fit, shape (2, 200)."""
    scale = np.sqrt(2 * stats.f.ppf(CONFIDENCE, 2, n_points - 2))
    # Normalize first: dG in joules is ~1e18 times smaller than ln(n).
    sigma = np.sqrt(np.diag(cov))
    chol = np.linalg.cholesky(cov / np.outer(sigma, sigma))
    phi = np.linspace(0, 2 * np.pi, 200)
    circle = np.array([np.cos(phi), np.sin(phi)])
    return center[:, None] + scale * sigma[:, None] * (chol @ circle)


def error_correlation(cov):
    return cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])


def print_correlation(label, x, y):
    if len(x) < 3:
        print(f"  {label:<14} n={len(x):<3} too few runs")
        return None
    pearson = stats.pearsonr(x, y)
    spearman = stats.spearmanr(x, y)
    print(f"  {label:<14} n={len(x):<3} Pearson r={pearson[0]:+.4f} (p={pearson[1]:.2g})   "
          f"Spearman rho={spearman[0]:+.4f} (p={spearman[1]:.2g})")
    return pearson


def main():
    setup_prl_style()
    set_output_dir(OUTPUT_DIR)

    if not OVERVIEW_FILE.exists():
        print(f"Error: Overview file not found at {OVERVIEW_FILE}")
        sys.exit(1)

    data = load_overview_file(OVERVIEW_FILE)
    inverse_t_hm = np.mean(1 / data[:, 0])
    t_hm = 1 / inverse_t_hm

    # Exact linear map (dG, ln n_hm) -> (dG, ln n0)
    to_intercept = np.array([[1.0, 0.0], [inverse_t_hm / K_B, 1.0]])

    centered, centered_cov, n_points, run_t_hm, is_hot = [], [], [], [], []
    for meas_id in np.unique(data[:, 2]):
        subset = data[data[:, 2] == meas_id]
        if len(subset) < 4:
            print(f"Warning: Skipping measurement {int(meas_id)}: fewer than 4 points")
            continue
        params, cov = fit_centered(subset[:, 0], subset[:, 1], inverse_t_hm)
        centered.append(params)
        centered_cov.append(cov)
        n_points.append(len(subset))
        run_t_hm.append(1 / np.mean(1 / subset[:, 0]))
        is_hot.append(subset[0, 3] > T_H_THRESHOLD_K)
    if len(centered) < 3:
        print("Error: At least three fitted runs are required")
        sys.exit(1)

    centered, centered_cov = np.array(centered), np.array(centered_cov)
    is_hot = np.array(is_hot)
    standard = centered @ to_intercept.T
    standard_cov = to_intercept @ centered_cov @ to_intercept.T

    # --- Test ----------------------------------------------------------------
    print(f"T_hm = {t_hm:.3f} K ({t_hm - 273.15:.3f} degC); "
          f"T_hm of single runs: {min(run_t_hm):.3f} to {max(run_t_hm):.3f} K")
    results = []
    for name, params, covs in (("(dG, ln n0): standard", standard, standard_cov),
                               ("(dG, ln n_hm): centered", centered, centered_cov)):
        errors = [error_correlation(c) for c in covs]
        print(f"\n{name}")
        print(f"  Fit-error correlation within runs: median {np.median(errors):+.6f}, "
              f"range {min(errors):+.6f} to {max(errors):+.6f}")
        results.append(print_correlation("all runs", params[:, 0], params[:, 1]))
        print_correlation("T_h = 70 degC", *params[is_hot].T)
        print_correlation("T_h = 30 degC", *params[~is_hot].T)

    observed = np.cov(centered.T)[0, 1]
    from_errors = centered_cov[:, 0, 1].mean()
    print("\nCovariance of (dG, ln n_hm) across runs [J]: "
          f"observed {observed:+.3g}, expected from fit errors {from_errors:+.3g}")

    r, p = results[1]
    if p < ALPHA:
        print(f"Result: correlation remains after centering (r={r:+.3f}, p={p:.2g} < {ALPHA}).\n"
              "It is evidence for a real effect only if the covariance expected from "
              "fit errors is small compared to the observed one.")
    else:
        print(f"Result: no significant correlation after centering (r={r:+.3f}, p={p:.2g}).\n"
              "The test gives no significant evidence for compensation beyond the fitting artifact.")

    # The runs cover different temperatures, so the choice of T_hm matters.
    print("\nSensitivity of the centered correlation to the reference temperature:")
    for t_ref in (min(run_t_hm), t_hm, max(run_t_hm)):
        ln_n_ref = standard[:, 1] - standard[:, 0] / (K_B * t_ref)
        r_ref, p_ref = stats.pearsonr(standard[:, 0], ln_n_ref)
        print(f"  T_ref = {t_ref:.2f} K: r={r_ref:+.3f} (p={p_ref:.2g})")

    # --- Plot ----------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(2 * FIG_WIDTH, 0.8 * FIG_WIDTH),
                             layout="constrained")
    for ax, params, covs in zip(axes, (standard, centered), (standard_cov, centered_cov)):
        for center, cov, n, hot in zip(params, covs, n_points, is_hot):
            color = COLOR_ORANGE if hot else COLOR_BLUE
            ellipse = confidence_ellipse(center, cov, n)
            ax.plot(ellipse[0] / DELTA_G_UNIT, ellipse[1], color=color, alpha=0.6, linewidth=0.7)
            ax.scatter(center[0] / DELTA_G_UNIT, center[1], color=color,
                       marker="o" if hot else "s", s=MARKER_SIZE, linewidths=0, zorder=3)
        ax.set_xlabel(r"$\Delta G$ (\SI{e-18}{\joule})")

    mean = standard.mean(axis=0)
    axes[0].axline((mean[0] / DELTA_G_UNIT, mean[1]), slope=DELTA_G_UNIT / (K_B * t_hm),
                   color="black", linestyle="--", linewidth=0.7, zorder=1)
    axes[0].set_ylabel(r"$\ln\!\left[\dot{n}_0 (\si{\per\cubic\metre\per\second})\right]$")
    axes[1].set_ylabel(r"$\ln\!\left[\dot{n}(T_\mathrm{hm}) (\si{\per\cubic\metre\per\second})\right]$")
    for ax, title, result in zip(axes, ("(a) Intercept at $1/T = 0$",
                                        r"(b) Centered at $1/T_\mathrm{hm}$"), results):
        r_label = "r > 0.999" if result[0] > 0.999 else f"r = {result[0]:.2f}"
        ax.set_title(f"{title}: ${r_label}$", fontsize=9)

    fig.legend(handles=[
        Line2D([], [], color=COLOR_ORANGE, marker="o", linestyle="none",
               label=r"$T_h = \SI{70}{\celsius}$"),
        Line2D([], [], color=COLOR_BLUE, marker="s", linestyle="none",
               label=r"$T_h = \SI{30}{\celsius}$"),
        Line2D([], [], color="0.5", linewidth=0.7,
               label=rf"{CONFIDENCE * 100:.0f}\% confidence region"),
        Line2D([], [], color="black", linestyle="--", linewidth=0.7,
               label=r"Slope $1/(k_B T_\mathrm{hm})$"),
    ], loc="outside lower center", ncols=4)

    output_path = get_output_dir() / FIGURE_NAME
    fig.savefig(output_path)
    print(f"\nPlot saved to: {output_path}")

    if "--show" in sys.argv:
        plt.show()


if __name__ == "__main__":
    main()

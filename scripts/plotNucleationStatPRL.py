#!/usr/bin/env python3
"""
Statistical analysis of nucleation data, formatted as two single-column
figures for Physical Review Letters (REVTeX 4.2, options ``aps,prl,reprint``).

Same data and fits as plotNucleationStat.py:
  (a) nucleation_stat_rates_prl.pdf  - all measured rates with their CNT fits;
  (b) nucleation_stat_params_prl.pdf - fit parameters (Delta G, ln n0) and the
      reference slope 1/(k_B <T_c>). Unlike plotNucleationStat.py, the
      confidence ellipses are not drawn.

Width = PRL \\columnwidth (246 pt), height = width / golden ratio, journal
font sizes; see plotting/prl_style.py. Titles are omitted (PRL uses captions).
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from analysis.data_loader import load_overview_file
from analysis.nucleation_analysis import get_linear_fit_parameters
from config.constants import K_B, COLOR_ORANGE, COLOR_BLUE
from config.paths import set_output_dir, get_output_dir
from plotting.prl_style import (
    setup_prl_style, create_prl_figure, save_prl_figure, MARKER_SIZE,
)

OVERVIEW_FILE = Path("/home/nicholas/Mpempa Videos/Messungen Jufo 2025 Temp Ramp/file_overview.csv")
OUTPUT_DIR = Path("/home/nicholas/Mpempa Videos/Messungen Jufo 2025 Temp Ramp/analysis_ouput")
RATES_NAME = "nucleation_stat_rates_prl.pdf"
PARAMS_NAME = "nucleation_stat_params_prl.pdf"

DELTA_G_UNIT = 1e-18  # Delta G axis is shown in units of 1e-18 J
T_H_THRESHOLD_K = 323.15  # 50 degC: separates T_h = 70 degC from T_h = 30 degC


def main():
    setup_prl_style()
    set_output_dir(OUTPUT_DIR)

    if not OVERVIEW_FILE.exists():
        print(f"Error: Overview file not found at {OVERVIEW_FILE}")
        sys.exit(1)

    data = load_overview_file(OVERVIEW_FILE)
    measurement_ids = range(int(np.max(data[:, 2])) + 1)

    # Fit parameters per measurement
    fit_parameters = []
    for meas_id in measurement_ids:
        subset = data[data[:, 2] == meas_id]
        temperatures = subset[:, 0]
        nucleation_rates = subset[:, 1]
        try:
            delta_g, ln_n0, _ = get_linear_fit_parameters(temperatures, nucleation_rates)
        except Exception as e:
            print(f"Warning: Could not fit measurement {meas_id}: {e}")
            continue
        fit_parameters.append((delta_g, ln_n0, meas_id, subset[0, 3]))
    fit_parameters = np.array(fit_parameters)

    # --- (a) Nucleation rates with linear (CNT) fits -------------------------
    fig1, ax1 = create_prl_figure()
    ax1.scatter(data[:, 0] - 273.15, data[:, 1], color="0.6", s=MARKER_SIZE,
                linewidths=0, zorder=2)
    for delta_g, ln_n0, meas_id, _ in fit_parameters:
        temperatures = data[data[:, 2] == meas_id, 0]
        grid = np.linspace(temperatures.min(), temperatures.max(), 200)
        ax1.plot(grid - 273.15, np.exp(ln_n0 - delta_g / (K_B * grid)),
                 color=COLOR_BLUE, zorder=3)
    ax1.legend(handles=[
        Line2D([], [], color="0.6", marker="o", linestyle="none", label="Measurements"),
        Line2D([], [], color=COLOR_BLUE, label="Linear fit"),
    ], loc="best")
    ax1.set_yscale("log")
    ax1.set_xlabel(r"$T_c$ (\si{\celsius})")
    ax1.set_ylabel(r"$\dot{n}$ (\si{\per\cubic\metre\per\second})")

    # --- (b) Fit parameter space -------------------------------------------
    fig2, ax2 = create_prl_figure()
    for fit_param in fit_parameters:
        color = COLOR_ORANGE if fit_param[3] > T_H_THRESHOLD_K else COLOR_BLUE
        ax2.scatter(fit_param[0] / DELTA_G_UNIT, fit_param[1], color=color,
                    s=MARKER_SIZE, linewidths=0, zorder=3)

    # Reference slope through the centroid of the fits. The harmonic mean of
    # the measured cooling temperatures is used, as in plotNucleationStat.py.
    harmonic_temp = 1 / np.mean(1 / data[:, 0])
    center = fit_parameters[:, :2].mean(axis=0)
    ax2.axline((center[0] / DELTA_G_UNIT, center[1]),
               slope=DELTA_G_UNIT / (K_B * harmonic_temp),
               color="black", linestyle="--", linewidth=0.7, zorder=1)

    ax2.legend(handles=[
        Line2D([], [], color=COLOR_ORANGE, marker="o", linestyle="none", label=r"$T_h = \SI{70}{\celsius}$"),
        Line2D([], [], color=COLOR_BLUE, marker="o", linestyle="none", label=r"$T_h = \SI{30}{\celsius}$"),
        Line2D([], [], color="black", linestyle="--", label=rf"Slope $1/(k_B \bar{{T}}_c)$"),
    ], loc="best")
    ax2.set_xlabel(r"$\Delta G$ (\SI{e-18}{\joule})")
    ax2.set_ylabel(r"$\ln\!\left[\dot{n}_0 (\si{\per\cubic\metre\per\second})\right]$")

    for fig, name in ((fig1, RATES_NAME), (fig2, PARAMS_NAME)):
        for path in save_prl_figure(fig, name, get_output_dir()):
            print(f"Plot saved to: {path}")

    # Summary
    print(f"\n{'ID':<5} {'ΔG [J]':<15} {'ln(ṅ₀)':<15} {'T_h (°C)':<15}")
    print("-" * 50)
    for fit_param in fit_parameters:
        print(f"{int(fit_param[2]):<5} {fit_param[0]:<15.2e} {fit_param[1]:<15.2e} "
              f"{fit_param[3] - 273.15:<15.1f}")

    if "--show" in sys.argv:
        plt.show()


if __name__ == "__main__":
    main()

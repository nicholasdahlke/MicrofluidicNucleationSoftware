#!/usr/bin/env python3
"""
Plot nucleation rate curves with CNT fits, formatted for a single column of
Physical Review Letters (REVTeX 4.2, options ``aps,prl,reprint``).

Same data and fits as plotNucleationCurve.py, but:
  * the figure width equals the PRL \\columnwidth (246 pt = 3.404 in), so it is
    included with \\includegraphics{...} at 100 % scale and no font rescaling;
  * the height is the width divided by the golden ratio (~2.10 in), a common
    aspect ratio for a single x-y panel that leaves enough vertical room for a
    three-decade log axis without wasting column space;
  * font sizes match the journal: 8 pt tick labels / legend (\\footnotesize)
    and 9 pt axis labels (\\small), Computer Modern like the REVTeX body text;
  * line widths and marker sizes are scaled down to suit the small figure;
  * the figure is saved with its exact size (no bbox 'tight' cropping).
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D

from analysis import get_linear_fit_parameters
from analysis.data_loader import load_overview_file
from config.constants import K_B
from config.paths import set_output_dir, get_output_dir
from plotting.plotting_utils import get_color
from plotting.prl_style import (
    setup_prl_style, create_prl_figure, save_prl_figure, MARKER_SIZE, RUN_MARKERS,
)

OVERVIEW_FILE = Path("/home/nicholas/Mpempa Videos/Messungen Jufo 2025 Temp Ramp/file_overview.csv")
OUTPUT_DIR = Path("/home/nicholas/Mpempa Videos/Messungen Jufo 2025 Temp Ramp/analysis_ouput")
OUTPUT_NAME = "nucleation_curve_prl.pdf"


def main():
    setup_prl_style()
    set_output_dir(OUTPUT_DIR)

    if not OVERVIEW_FILE.exists():
        print(f"Error: Overview file not found at {OVERVIEW_FILE}")
        sys.exit(1)

    data = load_overview_file(OVERVIEW_FILE)
    measurement_ids = range(int(np.max(data[:, 2])) + 1)

    fig, ax = create_prl_figure()
    # Colour encodes T_h; marker shape encodes the run number within its T_h group.
    runs_per_group: dict[float, list[str]] = {}

    for meas_id in measurement_ids:
        subset = data[data[:, 2] == meas_id]
        temperatures_k = subset[:, 0]
        nucleation_rates = subset[:, 1]
        try:
            delta_g, ln_n0, _ = get_linear_fit_parameters(temperatures_k, nucleation_rates)
        except Exception as e:
            print(f"Warning: Could not fit measurement {meas_id}: {e}")
            continue

        t_c = temperatures_k - 273.15
        t_h = subset[0, 3] - 273.15
        color = get_color(temperature=t_h)
        group_markers = runs_per_group.setdefault(t_h, [])
        if len(group_markers) >= len(RUN_MARKERS):
            raise ValueError(f"More than {len(RUN_MARKERS)} runs at T_h = {t_h} degC")
        marker = RUN_MARKERS[len(group_markers)]
        group_markers.append(marker)

        ax.scatter(t_c, nucleation_rates, color=color, marker=marker,
                   s=MARKER_SIZE, linewidths=0.6, zorder=3)

        fit_t = np.linspace(t_c.min(), t_c.max(), 100)
        fit_n_dot = np.exp(ln_n0) * np.exp(-delta_g / (K_B * (fit_t + 273.15)))
        ax.plot(fit_t, fit_n_dot, color=color, linestyle="--", zorder=2)

    # Legend: one row per T_h whose handle shows that group's run symbols side
    # by side, plus one row for the fit lines.
    handles, labels = [], []
    for t_h in sorted(runs_per_group, reverse=True):
        color = get_color(temperature=t_h)
        handles.append(tuple(
            Line2D([], [], color=color, marker=m, linestyle="none", markersize=3.0)
            for m in runs_per_group[t_h]
        ))
        labels.append(rf"$T_h = \SI{{{t_h:.0f}}}{{\celsius}}$")
    handles.append(Line2D([], [], color="0.4", linestyle="--"))
    labels.append("CNT fit")
    ax.legend(handles, labels, loc="upper right", handlelength=8.0,
              handler_map={tuple: HandlerTuple(ndivide=None, pad=0.0)})

    ax.set_yscale("log")
    ax.set_ylim(1e8, 1e11)
    ax.set_xlabel(r"$T_c$ (\si{\celsius})")
    ax.set_ylabel(r"$\dot{n}$ (\si{\per\cubic\metre\per\second})")

    for path in save_prl_figure(fig, OUTPUT_NAME, get_output_dir()):
        print(f"Plot saved to: {path}")

    if "--show" in sys.argv:
        plt.show()


if __name__ == "__main__":
    main()

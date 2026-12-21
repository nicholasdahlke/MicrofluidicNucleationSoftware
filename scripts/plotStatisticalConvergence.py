#!/usr/bin/env python3
"""
Plot statistical convergence for a single measurement

Two figures are created, both against the number of evaluated droplets N:
the unfrozen fraction p, and the relative change of the nucleation rate
n = -ln(p) / (t V) with respect to its value for all droplets. Residence time t
and droplet volume V are taken as constant, so they cancel in the relative change.
"""

import numpy as np

# Import configuration and analysis modules
from config.paths import *
from config.constants import DEFAULT_FIGSIZE, COLOR_BLUE
from plotting.plotting_utils import *
import matplotlib.pyplot as plt


def relative_rate_change(p_result):
    """
    Relative change of the nucleation rate with respect to its final value.

    Args:
        p_result: Unfrozen fraction after each droplet

    Returns:
        n_N / n_final - 1 for each droplet count N, NaN where p = 0 (rate undefined)
    """
    p = np.asarray(p_result, dtype=float)
    if not 0 < p[-1] < 1:
        raise ValueError("The final rate needs both frozen and unfrozen droplets")
    log_p = np.log(p, out=np.full_like(p, np.nan), where=p > 0)
    return log_p / log_p[-1] - 1


def main():
    """Main function to generate the statistical convergence plot for a single measurement"""
    # Setup
    setup_plot_style(FONT_CONFIG_STANDARD)

    # Set output directory
    set_output_dir("/home/nicholas/Mpempa Videos/Messungen Jufo 2025 Temp Ramp/analysis_ouput")

    # Read the droplet file
    case_file = "/home/nicholas/testvideo/700Ul Oel; 10Ul Wasser; 30 Warm; -39 Kalt; 47,8196 Framerate-11222024174140-0000-case.cf"
    droplets_file = get_droplets_file(case_file)
    droplet_data = np.loadtxt(droplets_file, delimiter=";", skiprows=1)

    # Calculate the statistical convergence curve
    p_result = []
    unfrozen = 0
    total = 0
    for row in droplet_data:
        total += 1
        if row[1] != 1.0:
            unfrozen += 1
        p_result.append(unfrozen / total)

    # Plot the result
    fig, ax = create_figure(DEFAULT_FIGSIZE)

    ax.plot(p_result, color=COLOR_BLUE, linestyle="-", marker="o", markersize=5)

    ax.set_ylabel(r"$p$")
    ax.set_xlabel("Droplet")

    # Save the result
    output_path = save_figure(fig, "nucleation_stat_convergence.pdf")
    print(f"Statistical convergence plot saved to: {output_path}")

    # Plot the relative change of the nucleation rate
    change = 100 * relative_rate_change(p_result)
    droplet_count = np.arange(1, len(change) + 1)

    fig, ax = create_figure(DEFAULT_FIGSIZE)
    ax.axhline(0, color="grey", linestyle="--")
    ax.plot(droplet_count, change, color=COLOR_BLUE, linestyle="-", marker="o", markersize=5)

    ax.set_ylabel(r"$(\dot{n}_N - \dot{n}_\mathrm{final}) / \dot{n}_\mathrm{final}$ (\%)")
    ax.set_xlabel("Number of droplets $N$")

    output_path = save_figure(fig, "nucleation_rate_relative_change.pdf")
    print(f"Relative rate change plot saved to: {output_path}")
    for n in (25, 50, 75, 100, 125, 150, 175):
        if n <= len(change):
            print(f"  N = {n:3d}: p = {p_result[n - 1]:.3f}, relative change = {change[n - 1]:+.1f} %")

    # Display plot
    plt.show()


if __name__ == "__main__":
    main()

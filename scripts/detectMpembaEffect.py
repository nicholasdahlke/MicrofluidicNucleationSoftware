#!/usr/bin/env python3
"""Compare warm and cold measurements using linear nucleation fits."""

from pathlib import Path
import sys

import numpy as np
from scipy.stats import mannwhitneyu

from config.constants import K_B
from analysis.data_loader import load_overview_file
from analysis.nucleation_analysis import get_linear_fit_parameters


def compare_fits(data):
    """Compare warm and cold groups using linear fit parameters."""
    fits = []
    groups = []
    inverse_temperatures = []
    for meas_id in np.unique(data[:, 2]):
        subset = data[data[:, 2] == meas_id]
        initial = subset[0, 3]
        if not np.isclose(initial, [303.15, 343.15]).any():
            continue
        temperatures, rates = subset[:, :2].T
        try:
            linear = get_linear_fit_parameters(temperatures, rates)[:2]
            if not np.isfinite(linear).all():
                raise ValueError("nonfinite fit parameters")
        except (ValueError, RuntimeError, np.linalg.LinAlgError, FloatingPointError) as error:
            print(f"Skipping measurement {meas_id} ({error})")
            continue
        fits.append(linear)
        groups.append(np.isclose(initial, 343.15))
        inverse_temperatures.append(np.mean(1 / temperatures))

    warm = np.array(groups, dtype=bool)
    if not warm.any() or warm.all():
        raise ValueError("Both 70 °C and 30 °C groups need successful linear fits")

    # Scale the two physical parameters so their units do not determine the axis.
    raw = np.asarray(fits)
    scale = raw.std(axis=0)
    scale[np.ptp(raw, axis=0) == 0] = 1
    parameters = (raw - raw.mean(axis=0)) / scale
    if not np.ptp(raw, axis=0).any():
        raise ValueError("Identical parameters leave no variation for PCA")
    # PCA: the first principal axis is the eigenvector of the covariance
    # matrix with the largest eigenvalue (eigh sorts eigenvalues ascending).
    covariance = np.cov(parameters, rowvar=False)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    axis = eigenvectors[:, -1]
    scores = parameters @ axis

    # Fix the arbitrary PCA sign before the one-sided test. Positive movement
    # along the axis should increase the mean predicted log rate.
    energy_step, intercept_step = axis * scale
    change = intercept_step - energy_step * np.mean(inverse_temperatures) / K_B
    if change == 0:
        raise ValueError("Cannot orient PCA by predicted log rate")
    if change < 0:
        scores *= -1

    print(f"Warm (70 °C) n={warm.sum()}, cold (30 °C) n={(~warm).sum()}")
    print("One-sided Mann-Whitney U test on linear fit PCA scores (warm > cold)")
    u, p = mannwhitneyu(scores[warm], scores[~warm], alternative="greater")
    print(f"U = {u:.1f}, p-value = {p:.5g}")
    print("Significant warm shift" if p < 0.05 else "No significant shift")


def main():
    """Load the measurement overview and compare temperature groups."""

    # Define overview file
    overview_file = Path("/home/nicholas/Mpempa Videos/Messungen Jufo 2025 Temp Ramp/file_overview.csv")

    if not overview_file.exists():
        print(f"Error: Overview file not found at {overview_file}")
        print("Please create a file_overview.csv with measurement files and temperatures")
        sys.exit(1)

    # Load data
    try:
        data = load_overview_file(overview_file)
    except Exception as e:
        print(f"Error loading overview file: {e}")
        sys.exit(1)

    try:
        compare_fits(data)
    except ValueError as error:
        sys.exit(f"Cannot compare fits ({error})")


if __name__ == "__main__":
    main()

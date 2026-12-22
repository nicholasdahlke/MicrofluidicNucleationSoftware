# Microfluidic Nucleation Software

[![CMake](https://img.shields.io/badge/CMake-3.20+-blue.svg)](https://cmake.org/)
[![C++](https://img.shields.io/badge/C%2B%2B-23-blue.svg)](https://en.wikipedia.org/wiki/C%2B%2B23)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-blue.svg)](https://opencv.org/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20601466.svg)](https://doi.org/10.5281/zenodo.20601466)

A comprehensive software suite for analyzing nucleation processes in microfluidic droplet systems. This project combines computer vision-based droplet detection with statistical analysis to investigate phenomena like the Mpemba effect (anomalous freezing behavior where hot water freezes faster than cold water).

## Features

- **Video-Based Droplet Analysis**: Automatic detection and tracking of microfluidic droplets using YOLO v5 neural networks
- **Real-Time Temperature Correlation**: Links droplet freezing events with precise temperature data
- **Nucleation Rate Calculation**: Computes nucleation rates from experimental data with binned analysis
- **Thermal Simulation**: Models thermal behavior in microfluidic systems
- **Statistical Analysis**: Mann-Whitney U (Wilcoxon rank-sum) tests on PCA scores of the fit parameters (two-sided) and on the fitted nucleation rate at a shared reference temperature (one-sided) to detect anomalous freezing effects
- **Interactive GUI**: Qt5-based application for experiment configuration and data visualization
- **Comprehensive Visualization**: Python scripts for plotting nucleation curves and statistical results

## Table of Contents

- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
- [Usage](#usage)
  - [GUI Application](#gui-application)
  - [Command-Line Tools](#command-line-tools)
  - [Analysis Scripts](#analysis-scripts)
- [Configuration](#configuration)
- [Project Structure](#project-structure)
- [License](#license)

## Getting Started

### Prerequisites

**System Requirements:**
- Linux operating system (tested on Ubuntu 24.04)
- CMake >= 3.20
- C++23 compatible compiler (GCC 12+ or Clang 14+)

**Required Libraries:**
- OpenCV 4.x (including the DNN module, which runs the ONNX models)
- Qt5 (Core and Widgets)
- Intel TBB (Threading Building Blocks)
- GNU Scientific Library (GSL)

**Runtime tools:**
- `zenity` (distance input during calibration in the GUI)
- `ffmpeg` (optional, for the video helper scripts)

**Python (Optional, for analysis scripts):**
- Python 3.10+
- NumPy, SciPy, Matplotlib
- A LaTeX installation (all plotting scripts render text with LaTeX)

### Installation

#### Ubuntu/Debian

Install system dependencies:

```bash
sudo apt-get update
sudo apt-get install -y \
    build-essential cmake \
    libopencv-dev \
    qtbase5-dev \
    libtbb-dev \
    libgsl-dev \
    zenity
```

#### Build from Source

```bash
# Clone repository
git clone https://github.com/nicholasdahlke/MicrofluidicNucleationSoftware.git
cd MicrofluidicNucleationSoftware

# Create and enter build directory
mkdir build && cd build

# Configure and build
cmake -DCMAKE_BUILD_TYPE=Release ..
cmake --build . -j$(nproc)
```

Executables will be in `build/apps/`:
- `MicrofluidicNucleationApp` - GUI application
- `MpembaPostEval` - Batch processing tool

#### Python Environment (For postprocessing of generated data)

```bash
cd scripts
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

### GUI Application

Interactive interface for experiment setup and real-time analysis:

```bash
./build/apps/MicrofluidicNucleationApp
```

**Workflow:**
1. Click **Open Videos** and select one or more video files (MP4, AVI, etc.)
2. Check the table and set the frame rate (fps), the heater temperature and the temperature of each video. A `.tc` file with the same name as the video is used automatically (see [Temperature Curves](#temperature-curves)); otherwise enter a fixed temperature in °C
3. Click **Load Config** and select an analysis config (`.cf`). It defines the YOLO model (`net_file`), so it is required
4. Click **Calibrate**: align the rectangle with the tubing using the sliders, press Enter and enter the real distance in mm. The calibration is done on the first video and applies to all of them
5. Click **Start Pre Analysis**
6. Click **Save Results**

The results are saved next to each video as `-droplets.csv`, `-volumes.csv`, `-speeds.csv`, `-experiment.cf` and `-case.cf`. The `-case.cf` file references the others and is the input for `MpembaPostEval`. Logs are written to `~/MpembaLogs`.

### Command-Line Tools

#### Batch Processing with MpembaPostEval

Calculates binned nucleation rates for all `-case.cf` files in a directory.

The paths are currently hardcoded: set `config_path` and `mpemba_directory` in `apps/MpembaPostEval.cpp` and rebuild before running:

```bash
./build/apps/MpembaPostEval
```

`src/NucleationCalculator.cpp` also contains a hardcoded output path for the simulated temperature profile (`thermal.csv`). If its folder does not exist, this file is not written; the results are not affected.

For each case file, the program waits for the number of bins on standard input (no prompt is shown). The results are written next to the case file as `-case-bin-results.csv`, with the bin center temperature in °C and the nucleation rate in m⁻³ s⁻¹.

The last bins contain the droplets recorded after the tubing has frozen shut, so they are not written. `ignore_last_bins` in the analysis config sets how many bins are ignored (default: 1): entering 11 bins gives 10 rows.

#### Configuration Files

Create analysis configs in TOML format (see `examples/analysis_config.cf`):

```toml
[config]
net_file = "resources/fixed_100_model.onnx"  # YOLO model, absolute or relative to the working directory
parallel = 100               # Frames per inference batch, must match the batch size of the model
frame_start = 0              # First frame to analyze
frame_stop = 0               # Last frame to analyze, 0 = process all frames
score_threshold = 0.7        # Minimum class score
confidence_threshold = 0.6   # Minimum detection confidence
nms_threshold = 0.4          # Non-max suppression
right_border_displacement = 1800  # No displacement is calculated for droplets right of this pixel value
max_movement_threshold_displacement = 1e4  # Larger displacements between frames (in pixels) are discarded
ignore_last_bins = 1         # MpembaPostEval: number of bins at the end to ignore
```

The models have a fixed batch size: use `parallel = 100` with `fixed_100_model.onnx` and `parallel = 50` with `fixed_50_model.onnx`. Both models are included in `resources/`. The example config uses the 50 model with an absolute path, so adjust `net_file` when starting from it.

Other keys in the example config currently have no effect on the analysis.

#### Temperature Curves

Temperature curves are stored in `.tc` files with one `COMMAND;temperature in °C;duration in ms` instruction per line (see `examples/temp_curve_example.tc`):

```
START_TEMP;-30;
LIN_RAMP_TIME;-35;240000
STABLE_TEMP;-35;0
```

A duration of 0 holds the temperature until the end of the video.

### Analysis Scripts

Python utilities for post-processing and visualization (in `scripts/`). Input and output paths are hardcoded, so set them in each script before running it:

```bash
cd scripts && source venv/bin/activate

# Run statistical tests, to check for an Mpemba Effect:
# - two-sided Mann-Whitney U test on PCA scores of the linear fit parameters
# - one-sided Mann-Whitney U test (warm > cold) on ln(n_hm), the fitted log rate at the
#   shared temperature T_hm, including its sensitivity to the reference temperature
# Only runs with a heater temperature of 30 °C or 70 °C are compared
python3 detectMpembaEffect.py

# Plot nucleation rate curves
python3 plotNucleationCurve.py

# Plot the fit parameters with confidence ellipses
python3 plotNucleationStat.py

# Krug test: is the correlation of the fit parameters only a fitting artifact?
# (add --show to open the figure)
python3 testEnthalpyEntropyCompensation.py

# Plot the statistical convergence for a single measurement: unfrozen fraction and
# relative change of the nucleation rate over the number of droplets
python3 plotStatisticalConvergence.py

# Visualize nucleation temperature dependency
python3 plotTempRampCurve.py

# Analyze isokinetic curves (OBSOLETE: newer analysis speaks against an isokinetic relationship)
python3 plotIsokineticCurves.py
```

**PRL figures:** `plotNucleationCurvePRL.py` and `plotNucleationStatPRL.py` create single-column PDF figures for *Physical Review Letters* (REVTeX 4.2). Set `OVERVIEW_FILE` and `OUTPUT_DIR` at the top of each script before running it. If a `paper/` folder exists at the repository root, the figures are also saved there, overwriting files with the same name. Add `--show` to open the figures.

**LaTeX:** All plotting scripts render text with LaTeX, so a LaTeX installation with `amsmath`, `amssymb` and `siunitx` is required:

```bash
sudo apt-get install -y texlive-latex-extra texlive-science cm-super dvipng
```

**Helper scripts:**
- `changeGamma.sh <video>...`: Applies a gamma correction of 0.4 (requires `ffmpeg`)
- `mirrorVideos.sh <video>...`: Mirrors videos horizontally (requires `ffmpeg`)
- `createEmptyTemperatureCurves.sh <folder>...`: Creates an empty `.tc` file for each `.mp4` file

The video scripts replace the given file and move the original to an `old_videos` folder next to it.

**Expected data format:**
- Overview CSV, separated by semicolons, with the columns `measurement_file` (path to the `-case.cf` file) and `temperature` (heater temperature in °C)
- `-case-bin-results.csv` files from MpembaPostEval, next to the case files
- `-droplets.csv` files from the GUI (only for `plotStatisticalConvergence.py`)

## Configuration

### Experiment Parameters

Define experiments by specifying:
- Video recording path
- Frame rate (fps)
- Pixel calibration factor (m/px, determined by the calibration in the GUI)
- Heater temperature
- Temperature curve or fixed temperature

The GUI saves these parameters, except for the temperature curve, together with the tubing and cooler properties in the `-experiment.cf` file.

## Project Structure

```
MicrofluidicNucleationSoftware/
├── src/                          # Core implementations
│   ├── VideoAnalyzer.cpp         # Frame processing & tracking
│   ├── YoloV5.cpp                # Neural network inference
│   ├── NucleationCalculator.cpp  # Rate calculations
│   ├── ThermalSimulation.cpp     # Thermal modeling
│   └── ...
├── include/                      # Header files
│   ├── MicrofluidicNucleation/  # Core library
│   ├── MicrofluidicNucleationGui/ # GUI components
│   └── MicroCalibrator/          # Calibration tools
├── apps/                         # Executables
│   ├── MpembaGUI.cpp             # Main GUI application
│   └── MpembaPostEval.cpp        # Nucleation Binning Calculator
├── scripts/                      # Python analysis
│   ├── analysis/                 # Analysis modules
│   ├── plotting/                 # Visualization
│   ├── config/                   # Constants
│   └── *.py                      # Individual scripts
├── examples/                     # Sample configs
└── resources/                    # YOLO ONNX models
```

### Core Dependencies

- **OpenCV**: Video I/O, image processing and neural network inference
- **Intel TBB**: Multi-threaded frame processing
- **Qt5**: GUI framework
- **GSL**: Mathematical functions
- **[spdlog](https://github.com/gabime/spdlog)**: Logging
- **[toml++](https://github.com/marzer/tomlplusplus)**: Configuration parsing

## License

This project is licensed under the MIT License, see [LICENSE](LICENSE).

**Version**: 3.2 | **Last Updated**: December 2026

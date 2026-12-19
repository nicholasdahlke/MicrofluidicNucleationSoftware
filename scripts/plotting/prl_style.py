"""Matplotlib style and figure geometry for single-column APS PRL figures.

Matches REVTeX 4.2 with options ``aps,prl,reprint``: \\columnwidth = 246 pt,
10 pt body text, 9 pt (\\small) axis labels, 8 pt (\\footnotesize) tick labels.
Figures created here have exactly the column width, so they are included with
\\includegraphics[width=\\columnwidth]{...} without any font rescaling.
"""

from pathlib import Path

import matplotlib.pyplot as plt

PT_PER_INCH = 72.27                       # TeX points per inch
PRL_COLUMN_WIDTH_PT = 246.0               # \columnwidth in revtex4-2 prl, reprint
GOLDEN_RATIO = (1 + 5 ** 0.5) / 2
FIG_WIDTH = PRL_COLUMN_WIDTH_PT / PT_PER_INCH   # 3.404 in
FIG_HEIGHT = FIG_WIDTH / GOLDEN_RATIO           # 2.104 in

PRL_STYLE = {
    "text.usetex": True,
    "font.family": "serif",
    "font.serif": ["Computer Modern Roman"],
    "text.latex.preamble": r"\usepackage{amsmath} \usepackage{amssymb} \usepackage{siunitx}",
    "font.size": 8,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "axes.linewidth": 0.6,
    "lines.linewidth": 0.9,
    "lines.markersize": 3.0,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.minor.width": 0.4,
    "ytick.minor.width": 0.4,
    "xtick.major.size": 3.0,
    "ytick.major.size": 3.0,
    "xtick.minor.size": 1.5,
    "ytick.minor.size": 1.5,
    "legend.frameon": False,
    "legend.handletextpad": 0.3,
    "legend.borderaxespad": 0.3,
    "savefig.pad_inches": 0.0,
    "pdf.fonttype": 42,
}
MARKER_SIZE = 7  # scatter area in pt^2 (~3 pt diameter)
# Filled, clearly distinguishable shapes; index k marks the k-th run of a group.
RUN_MARKERS = ["o", "s", "^", "v", "D", "<", ">", "p", "h", "*"]

# The paper/ folder at the repository root holds the LaTeX manuscript.
PAPER_DIR = Path(__file__).resolve().parent.parent.parent / "paper"


def setup_prl_style() -> None:
    """Apply the PRL rcParams."""
    plt.rcParams.update(PRL_STYLE)


def create_prl_figure(height: float = FIG_HEIGHT) -> tuple:
    """Create a single-column figure (width = PRL \\columnwidth)."""
    fig, ax = plt.subplots(figsize=(FIG_WIDTH, height), layout="constrained")
    fig.get_layout_engine().set(w_pad=1 / PT_PER_INCH, h_pad=1 / PT_PER_INCH)
    return fig, ax


def save_prl_figure(fig, filename: str, output_dir: Path) -> list[Path]:
    """Save at exact size (no bbox 'tight') to output_dir and, if present, paper/."""
    paths = []
    for directory in (Path(output_dir), PAPER_DIR):
        if directory.is_dir():
            path = directory / filename
            fig.savefig(path)
            paths.append(path)
    return paths

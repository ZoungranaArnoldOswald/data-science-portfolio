"""Shared chart style for the portfolio.

One validated categorical palette (fixed slot order, never cycled), a single-hue
sequential ramp, recessive axes and grid, thin marks. Every project imports this
file so all charts read as one system.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import ticker  # noqa: E402

# Categorical slots - fixed order (validated for colour-vision deficiency).
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE, ORANGE, AQUA = SERIES[0], SERIES[1], SERIES[2]
# Single-hue sequential ramp (light -> dark).
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
# Status colours - reserved for good / warning / critical, always paired with a label.
GOOD, WARNING, SERIOUS, CRITICAL = "#0aac23", "#fbb315", "#f18a59", "#dc3c3d"
INK, INK_2, GRID, MUTED = "#191919", "#666666", "#e6e6e6", "#b8b8b8"


def apply() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK_2,
            "axes.edgecolor": MUTED,
            "axes.linewidth": 0.8,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.titlepad": 24,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": INK_2,
            "ytick.color": INK_2,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "lines.linewidth": 2,
            "legend.frameon": False,
            "legend.fontsize": 9,
            "svg.fonttype": "path",
        }
    )


def subtitle(ax, text: str) -> None:
    """Grey one-line subtitle under the bold title."""
    ax.text(0, 1.02, text, transform=ax.transAxes, color=INK_2, fontsize=9, va="bottom")


def source(fig, text: str) -> None:
    """Source line below everything else (the tight bounding box keeps it in the saved file)."""
    fig.text(0.01, -0.015, text, color=INK_2, fontsize=7.5, ha="left", va="top")


def money(ax, axis: str = "y", unit: str = "") -> None:
    """Compact money ticks: 1.2M, 850k."""

    def fmt(v, _):
        a = abs(v)
        if a >= 1e9:
            s = f"{v/1e9:.1f}B"
        elif a >= 1e6:
            s = f"{v/1e6:.1f}M"
        elif a >= 1e3:
            s = f"{v/1e3:.0f}k"
        else:
            s = f"{v:.0f}"
        return s.replace(".0B", "B").replace(".0M", "M") + unit

    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(ticker.FuncFormatter(fmt))


def pct(ax, axis: str = "y", decimals: int | None = None) -> None:
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(ticker.PercentFormatter(1.0, decimals=decimals))


def save(fig, path) -> None:
    fig.savefig(path, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


def end_labels(ax, x, items, min_gap_frac: float = 0.045, dx=None, fontsize: float = 8.5) -> None:
    """Direct labels at the right end of lines, nudged apart so they never collide.

    items: list of (y, text, color). min_gap_frac is the minimum vertical gap as a
    fraction of the y-axis span.
    """
    lo, hi = ax.get_ylim()
    gap = (hi - lo) * min_gap_frac
    items = sorted(items, key=lambda t: t[0])
    placed: list[float] = []
    for y, _t, _c in items:
        placed.append(max(y, placed[-1] + gap) if placed else y)
    # shift down if the top label went above the axis
    over = placed[-1] - (hi - gap / 2) if placed else 0
    if over > 0:
        placed = [p - over for p in placed]
    for (y, text, color), py in zip(items, placed):
        ax.text(x + dx if dx is not None and not (isinstance(dx, (int, float)) and dx == 0) else x, py, text,
                va="center", fontsize=fontsize, color=color)

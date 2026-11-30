"""Plot style for the poster figures (the style of León Garcia's uprates deck and headroom figures):
AV Hershey Complex type, outward ticks, open top/right, light y-grid, thin dark edges on marks,
direct labels, notes in slate. Figures are drawn at their printed poster size, so point sizes are real."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
FONT = str(ROOT / "assets" / "fonts" / "AVHersheyComplexMedium.otf")
fm.fontManager.addfont(FONT)
HERSHEY = fm.FontProperties(fname=FONT).get_name()

# palette (uprates deck): blue nudged from #3D6B9E to pass the chroma floor
PGE = "#3A6AA6"     # PG&E
SCE = "#1FA89C"     # SCE
S5 = "#E0A23C"      # 5 MW screen (6.25 MW required)
S20 = "#C65A2E"     # 20 MW screen (25 MW required)
NAVY = "#1A2A4A"
RUST = "#8F3B1E"
INK = "#1A1A1A"
SLATE = "#56648A"
GRID = "#DDDDDD"
EDGE = "#2B2B2B"
DOT = "#BFC3CB"
HELD = "#A3A8B0"
PALE = "#EEF1F6"
DPI = 200


def use(base=24):
    plt.rcParams.update({
        "font.family": HERSHEY, "font.size": base,
        "axes.unicode_minus": True,
        "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": EDGE,
        "xtick.color": INK, "ytick.color": INK,
        "axes.linewidth": 1.3, "axes.spines.top": False, "axes.spines.right": False,
        "axes.labelsize": base + 2, "axes.labelpad": 10,
        "xtick.labelsize": base, "ytick.labelsize": base,
        "xtick.direction": "out", "ytick.direction": "out",
        "xtick.major.size": 7, "ytick.major.size": 7,
        "xtick.major.width": 1.3, "ytick.major.width": 1.3,
        "xtick.minor.size": 4, "ytick.minor.size": 4,
        "xtick.minor.width": 1.0, "ytick.minor.width": 1.0,
        "axes.grid": False, "grid.color": GRID, "grid.linewidth": 1.0,
        "legend.frameon": False, "legend.fontsize": base, "legend.handlelength": 1.4,
        "hatch.linewidth": 1.4, "hatch.color": EDGE,
        "figure.facecolor": "white", "savefig.facecolor": "white",
        "lines.solid_capstyle": "butt",
    })


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / name, dpi=DPI, metadata={"Software": None})
    plt.close(fig)

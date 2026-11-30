import numpy as np, matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullFormatter, FixedFormatter
import style as H
from data import sites
H.use(24)
S = sites()
fig = plt.figure(figsize=(15.4, 7.6))
ax = fig.add_axes([0.088, 0.25, 0.885, 0.72])
xs = np.logspace(0, np.log10(200), 1500)
labels = {}
for u, col in (("PG&E", H.PGE), ("SCE", H.SCE)):
    U = [r for r in S if r["utility"] == u]
    n = len(U)
    best = np.array([r["best"] if r["best"] is not None else -1e9 for r in U])
    ys = np.array([(best >= x).sum() / n * 100 for x in xs])
    ax.step(xs, ys, where="post", color=col, lw=3.6, zorder=4)
    labels[u] = (n, best)
ax.set_xscale("log")
ax.set_xlim(1, 200)
ax.set_ylim(0, 80)
ax.xaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 50, 100, 200]))
ax.xaxis.set_major_formatter(FixedFormatter(["1", "2", "5", "10", "20", "50", "100", "200"]))
ax.xaxis.set_minor_formatter(NullFormatter())
ax.set_yticks([0, 20, 40, 60, 80])
ax.set_yticklabels(["0%", "20%", "40%", "60%", "80%"])
ax.yaxis.grid(True, color=H.GRID, lw=1.0, zorder=0)
ax.set_axisbelow(True)
ax.set_xlabel("Lowest margin, 2026 to 2030, at the site's best bank (MW, log scale)")
ax.set_ylabel("Sites with at least this margin")
for x, col, txt in ((6.25, H.S5, "5 MW site:\nneeds 6.25 MW"), (25, H.S20, "20 MW site:\nneeds 25 MW")):
    ax.axvline(x, color=col, lw=2.8, ls=(0, (6, 4)), zorder=3)
    ax.text(x * 1.07, 78.5, txt, color=H.INK, fontsize=23, va="top", ha="left", linespacing=1.15)

def pt(u, x, tx, ty, ha):
    n, best = labels[u]
    k = int((best >= x).sum())
    y = k / n * 100
    col = H.PGE if u == "PG&E" else H.SCE
    ax.plot([x], [y], marker="o", ms=14, mfc=col, mec=H.EDGE, mew=1.5, zorder=6)
    pct = f"{y:.0f}%" if y >= 10 else f"{y:.1f}%"
    ax.annotate(f"{u}: {pct} ({k} sites)", xy=(x, y), xytext=(tx, ty), fontsize=23,
                ha=ha, va="center", color=H.INK, zorder=7,
                arrowprops=dict(arrowstyle="-", color=H.SLATE, lw=1.3, shrinkA=3, shrinkB=8))
pt("SCE", 6.25, 8.6, 53, "left")
pt("PG&E", 6.25, 5.0, 19, "right")
pt("SCE", 25, 33, 29, "left")
pt("PG&E", 25, 33, 19.5, "left")
# direct line names with short swatches
def name(x, y, txt, col, va):
    ax.plot([x, x * 1.09], [y, y], color=col, lw=3.6, solid_capstyle="butt", zorder=5)
    ax.text(x * 1.13, y, txt, color=H.INK, fontsize=24, ha="left", va="center", zorder=5)
name(1.9, 70.5, f"SCE, {labels['SCE'][0]} sites", H.SCE, "center")
name(1.12, 33.0, f"PG&E, {labels['PG&E'][0]} sites", H.PGE, "center")
off = {u: round(100 * (1 - (labels[u][1] >= 1).sum() / labels[u][0])) for u in labels}
fig.text(0.088, 0.012, "One value per site: its best usable bank. Sites with no usable bank, or under 1 MW,\n"
         f"fall off the left edge (PG&E {off['PG&E']}%, SCE {off['SCE']}%).", fontsize=20, color=H.SLATE,
         ha="left", va="bottom", linespacing=1.25)
H.save(fig, "fig_survival.png")

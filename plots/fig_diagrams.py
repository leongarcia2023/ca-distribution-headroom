import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
import style as H
from data import BANKS
H.use(22)

def arrow(ax, x0, y0, x1, y1, lw=2.4, col=H.NAVY):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=26, lw=lw,
                                 color=col, shrinkA=0, shrinkB=0, zorder=5))

# ---------------- background schematic ----------------
FW, FH = 14.4, 5.6
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, FW); ax.set_ylim(0, FH); ax.axis("off")
boxes = [(0.1, "Transmission and\nsub-transmission\nlines"),
         (3.75, "Substation\ntransformer bank"),
         (7.4, "Distribution\nfeeders,\n4 to 33 kV"),
         (11.05, "New loads: data\ncenters, EV hubs,\nheat pumps")]
bw, bh, by = 3.2, 1.85, 3.55
for i, (x, t) in enumerate(boxes):
    hl = i == 1
    ax.add_patch(Rectangle((x, by), bw, bh, facecolor=H.PALE if hl else "white", edgecolor=H.EDGE,
                           lw=2.2 if hl else 1.3, zorder=3))
    ax.text(x + bw / 2, by + bh / 2, t, ha="center", va="center", fontsize=22.5, linespacing=1.15, zorder=4)
    if i < 3:
        arrow(ax, x + bw + 0.05, by + bh / 2, boxes[i + 1][0] - 0.05, by + bh / 2)
# capacity bar under the bank, widened for legibility
bx0, bx1, byb, bhb = 1.6, 12.8, 1.35, 0.78
load = 0.62
ax.add_patch(Rectangle((bx0, byb), (bx1 - bx0) * load, bhb, facecolor=H.NAVY, edgecolor=H.EDGE, lw=1.3, zorder=3))
ax.add_patch(Rectangle((bx0 + (bx1 - bx0) * load, byb), (bx1 - bx0) * (1 - load), bhb, facecolor="white",
                       edgecolor=H.EDGE, lw=1.3, hatch="//", zorder=3))
ax.text(bx0 + (bx1 - bx0) * load / 2, byb + bhb / 2, "forecast peak load, 2026 to 2030", color="white",
        ha="center", va="center", fontsize=22, zorder=4)
mx = bx0 + (bx1 - bx0) * (1 + load) / 2
ax.text(mx, byb + bhb / 2, "planning margin", ha="center", va="center", fontsize=22, zorder=5,
        bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"))
ax.plot([bx0, bx0], [byb + bhb + 0.08, byb + bhb + 0.32], color=H.EDGE, lw=1.3)
ax.plot([bx1, bx1], [byb + bhb + 0.08, byb + bhb + 0.32], color=H.EDGE, lw=1.3)
ax.plot([bx0, bx1], [byb + bhb + 0.2, byb + bhb + 0.2], color=H.EDGE, lw=1.3)
ax.text((bx0 + bx1) / 2, byb + bhb + 0.24, "bank rating (MW)", ha="center", va="bottom", fontsize=21,
        bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
ax.plot([3.75 + bw / 2, 3.75 + bw / 2], [by - 0.02, byb + bhb + 0.62], color=H.SLATE, lw=1.3, ls=(0, (3, 3)))
ax.text(FW / 2, 0.55, "Planning margin = rating minus forecast peak load. It is the load a bank can add\n"
        "before the utility's own forecast reaches its limit.", ha="center", va="center", fontsize=20.5,
        color=H.SLATE, linespacing=1.2)
H.save(fig, "fig_schematic.png")

# ---------------- methods pipeline ----------------
FW, FH = 14.4, 4.45
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, FW); ax.set_ylim(0, FH); ax.axis("off")
steps = [("1 Download", "5 public ArcGIS\nlayers, every\nobject ID,\nhashed copy"),
         ("2 Clean", "placeholders\n−99.99, −9999\nheld, never\nsubtracted"),
         ("3 Margin", "per bank-year.\nPG&E: rating\nminus load.\nSCE: published"),
         ("4 Bank", "lowest margin,\n2026 to 2030"),
         ("5 Site", "best single\nbank; banks\nnever added"),
         ("6 Screen", "6.25 MW for a\n5 MW site;\n25 MW for a\n20 MW site")]
n = len(steps); gap = 0.3
bw = (FW - 0.16 - gap * (n - 1)) / n
by, bh = 1.32, 3.0
for i, (t, d) in enumerate(steps):
    x = 0.08 + i * (bw + gap)
    last = i == n - 1
    ax.add_patch(Rectangle((x, by), bw, bh, facecolor=H.PALE if last else "white", edgecolor=H.EDGE,
                           lw=2.2 if last else 1.3, zorder=3))
    ax.text(x + 0.13, by + bh - 0.17, t, ha="left", va="top", fontsize=23, zorder=4)
    ax.plot([x + 0.13, x + bw - 0.13], [by + bh - 0.72, by + bh - 0.72], color="#C9CDD4", lw=1.3, zorder=4)
    ax.text(x + 0.13, by + bh - 0.86, d, ha="left", va="top", fontsize=19, linespacing=1.22, zorder=4)
    if i < n - 1:
        arrow(ax, x + bw + 0.02, by + bh / 2, x + bw + gap - 0.02, by + bh / 2, lw=2.2)
n_sites = len({a["site"] for a in BANKS})
notes = {0: f"{len(BANKS):,} banks\nat {n_sites:,} sites", 1: f"{sum(not a['usable'] for a in BANKS)} banks\nheld",
         2: f"{5 * len(BANKS):,}\nbank-years"}
for i, txt in notes.items():
    x = 0.08 + i * (bw + gap)
    ax.text(x + bw / 2, 0.66, txt, ha="center", va="center", fontsize=19.5, color=H.SLATE, linespacing=1.15)
x0 = 0.08 + 3 * (bw + gap); x1 = 0.08 + 5 * (bw + gap) + bw
ax.text((x0 + x1) / 2, 0.66, "grid-need flags are kept\nwith each site", ha="center", va="center", fontsize=19.5,
        color=H.SLATE, linespacing=1.15)
H.save(fig, "fig_pipeline.png")

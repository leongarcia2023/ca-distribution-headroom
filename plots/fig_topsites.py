import re
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import style as H
from data import S20
H.use(23)

def nice(r):
    if r["utility"] == "SCE":
        m = re.search(r"(\d+(?:\.\d+)?/\d+(?:\.\d+)?)$", r["asset_id"])
        return f'{r["station"]} {m.group(1)} kV' if m else r["station"]
    nm = r["station"].title()
    g = re.match(r"(.+?) Group\b", nm)
    return f"{g.group(1)} group" if g else nm

top = sorted(S20, key=lambda r: -r["margin"])[:15]
n = len(top)
fig = plt.figure(figsize=(14.2, 7.9))
ax = fig.add_axes([0.335, 0.175, 0.645, 0.775])
for i, r in enumerate(top):
    y = n - 1 - i
    col = H.PGE if r["utility"] == "PG&E" else H.SCE
    if r["site_flag"]:
        ax.barh(y, r["margin"], height=0.68, facecolor=col, edgecolor="none", hatch="//",
                hatchcolor="white", lw=0, zorder=3)
        ax.barh(y, r["margin"], height=0.68, facecolor="none", edgecolor=H.EDGE, lw=0.9, zorder=4)
    else:
        ax.barh(y, r["margin"], height=0.68, facecolor=col, edgecolor=H.EDGE, lw=0.9, zorder=3)
    ax.text(r["margin"] + 1.5, y, f'{r["margin"]:.0f}', va="center", ha="left", fontsize=22, color=H.INK)
ax.set_yticks(range(n))
ax.set_yticklabels([f'{nice(r)} ({r["utility"]})' for r in top][::-1], fontsize=21)
ax.tick_params(axis="y", length=0, pad=8)
ax.set_xlim(0, 152)
ax.set_ylim(-0.6, n + 0.35)
ax.set_xticks([0, 25, 50, 75, 100, 125])
ax.xaxis.grid(True, color=H.GRID, lw=1.0, zorder=0)
ax.set_axisbelow(True)
ax.set_xlabel("Lowest margin, 2026 to 2030 (MW)")
ax.plot([25, 25], [-0.6, n - 0.35], color=H.S20, lw=2.8, ls=(0, (6, 4)), zorder=5)
ax.text(25, n - 0.25, "25 MW needed for a 20 MW site", fontsize=20, color=H.INK, va="bottom", ha="left")
ax.spines["left"].set_visible(False)
hs = [Patch(facecolor=H.SCE, edgecolor=H.EDGE, lw=0.9, label="SCE"),
      Patch(facecolor=H.PGE, edgecolor=H.EDGE, lw=0.9, label="PG&E"),
      Patch(facecolor=H.HELD, edgecolor=H.EDGE, hatch="//", hatchcolor="white", lw=0.9,
            label="published grid\nneed at site")]
ax.legend(handles=hs, loc="lower right", bbox_to_anchor=(1.0, 0.0), fontsize=21, handlelength=1.3,
          handleheight=1.0, labelspacing=0.5)
fig.text(0.015, 0.008, f"Top {n} of the {len(S20)} sites that pass the 20 MW screen. One bank per site; banks are never added.",
         fontsize=19, color=H.SLATE, ha="left", va="bottom")
H.save(fig, "fig_topsites.png")

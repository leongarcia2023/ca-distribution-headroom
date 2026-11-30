import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import style as H
from data import BANKS, GAPS
H.use(22)
pge = [a for a in BANKS if a["utility"] == "PG&E"]
sce = [a for a in BANKS if a["utility"] == "SCE"]
P_ok = sum(not a["issues"] for a in pge)
P_ph = sum("missing_or_sentinel_input" in a["issues"] for a in pge)
P_neg = sum("nonpositive_rating_or_negative_load_requires_review" in a["issues"] for a in pge)
S_chk = sum((not a["issues"]) and a["components"] == "match" for a in sce)
S_wh = sum((not a["issues"]) and a["components"] == "withheld" for a in sce)
S_neg = sum(bool(a["issues"]) for a in sce)
S_gap = len(GAPS)
assert P_ok + P_ph + P_neg == len(pge) and S_chk + S_wh + S_neg == len(sce)

FW, FH = 15.4, 5.0
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0.135, 0.215, 0.445, 0.755])
h = 0.52
yP, yS = 1.0, 0.0
STY = {"pge": dict(fc=H.PGE), "held": dict(fc=H.HELD), "sce": dict(fc=H.SCE),
       "sce_wh": dict(fc=H.SCE, hatch="//", hc="white"), "gap": dict(fc="white", hatch="//", hc=H.HELD)}
def seg(y, x0, w, key):
    s = STY[key]
    ax.barh(y, w, left=x0, height=h, facecolor=s["fc"], edgecolor="none", hatch=s.get("hatch"),
            hatchcolor=s.get("hc", "white"), lw=0, zorder=3)
    ax.barh(y, w, left=x0, height=h, facecolor="none", edgecolor=H.EDGE, lw=1.0, zorder=4)
seg(yP, 0, P_ok, "pge"); seg(yP, P_ok, P_ph + P_neg, "held")
x = 0
for w, k in ((S_chk, "sce"), (S_wh, "sce_wh"), (S_neg, "held"), (S_gap, "gap")):
    seg(yS, x, w, k); x += w
ax.text(P_ok / 2, yP, f"{P_ok:,}", ha="center", va="center", fontsize=26, color="white", zorder=6)
ax.text(P_ok + (P_ph + P_neg) / 2, yP, f"{P_ph + P_neg}", ha="center", va="center", fontsize=24, color=H.INK, zorder=6)
ax.text(S_chk / 2, yS, f"{S_chk}", ha="center", va="center", fontsize=26, color=H.INK, zorder=6)
ax.text(S_chk + S_wh / 2, yS, f"{S_wh}", ha="center", va="center", fontsize=24, color=H.INK, zorder=6,
        bbox=dict(boxstyle="square,pad=0.12", fc="white", ec="none"))
ax.set_yticks([yS, yP])
ax.set_yticklabels([f"SCE\n{len(sce) + S_gap} banks", f"PG&E\n{len(pge):,} banks"], fontsize=22, linespacing=1.15)
ax.tick_params(axis="y", length=0, pad=10)
ax.spines["left"].set_visible(False)
ax.set_xlim(0, 1250)
ax.set_ylim(-0.5, 1.5)
ax.set_xticks([0, 250, 500, 750, 1000, 1250])
ax.set_xticklabels(["0", "250", "500", "750", "1,000", "1,250"])
ax.set_xlabel("Transformer banks and bank groups", labelpad=6)

# key, one block per bar, aligned with each bar
def to_fig_y(yd):
    return fig.transFigure.inverted().transform(ax.transData.transform((0, yd)))[1]
kx = 0.615
def key(ytop, items):
    yy = ytop
    for k, txt in items:
        s = STY[k]
        sw, sh = 0.30 / FW, 0.24 / FH
        r = Rectangle((kx, yy - sh / 2), sw, sh, transform=fig.transFigure, facecolor=s["fc"],
                      edgecolor=H.EDGE, lw=0.9, hatch=s.get("hatch"))
        if s.get("hatch"):
            r.set_hatchcolor(s.get("hc", "white"))
        fig.add_artist(r)
        fig.text(kx + sw + 0.008, yy + (0.0 if "\n" not in txt else -0.035), txt, fontsize=19.5, va="center", ha="left", color=H.INK, linespacing=1.15)
        yy -= 0.082
yp = to_fig_y(yP) + 0.04
key(yp, [("pge", f"{P_ok:,} with a margin in all five years"),
         ("held", f"{P_ph + P_neg} held: −99.99 placeholder ({P_ph})\nor negative load ({P_neg})")])
ys = to_fig_y(yS) + 0.115
key(ys, [("sce", f"{S_chk} margins equal limit minus demand"),
         ("sce_wh", f"{S_wh} margins kept, components withheld"),
         ("held", f"{S_neg} held: negative component"),
         ("gap", f"{S_gap} on the map, no capacity record")])
H.save(fig, "fig_coverage.png")

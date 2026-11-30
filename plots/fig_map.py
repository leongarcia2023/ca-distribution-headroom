import json, math
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch
import style as H
from data import sites
H.use(20)
NE = str(H.ROOT / "assets" / "naturalearth") + "/"
REG = json.load(open(NE + "ca_region.json"))
LAKES = json.load(open(NE + "ca_lakes.json"))
S = sites()

X0, X1, Y0, Y1 = -125.45, -113.55, 32.2, 42.2
K = math.cos(math.radians((Y0 + Y1) / 2))
MW = 9.3                                   # map width, inches
MH = MW * (Y1 - Y0) / ((X1 - X0) * K)      # map height, inches
FW, FH = 14.2, MH
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, MW / FW, 1])
ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_aspect(1 / K)
ax.axis("off")

def polys(g):
    return [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]

def patch(rings, **kw):
    v, c = [], []
    for r in rings:
        if len(r) < 3: continue
        v += [tuple(p[:2]) for p in r]
        c += [Path.MOVETO] + [Path.LINETO] * (len(r) - 2) + [Path.CLOSEPOLY]
    return PathPatch(Path(v, c), **kw)

for nm, g in REG.items():
    ca = nm == "California"
    for rings in polys(g):
        ax.add_patch(patch(rings, facecolor="#F1F2F4" if ca else "white",
                           edgecolor="#5F6673" if ca else "#CDD1D8", lw=1.3 if ca else 0.9,
                           zorder=2 if ca else 1))
for nm, g in LAKES.items():
    for rings in polys(g):
        ax.add_patch(patch(rings, facecolor="white", edgecolor="#AEB4BE", lw=0.6, zorder=2.5))

other = [r for r in S if not r["s5"]]
s5only = [r for r in S if r["s5"] and not r["s20"]]
s20 = [r for r in S if r["s20"]]
s20n = [r for r in s20 if not r["flag"]]
s20f = [r for r in s20 if r["flag"]]
STY = {
    "other": dict(s=15, c=H.DOT, lw=0, zorder=3),
    "s5": dict(s=58, c=H.S5, edgecolors=H.EDGE, linewidths=0.6, zorder=4),
    "s20f": dict(s=150, facecolors="white", edgecolors=H.S20, linewidths=2.6, zorder=5),
    "s20n": dict(s=150, c=H.S20, edgecolors=H.EDGE, linewidths=0.9, zorder=6),
}
for key, rows in (("other", other), ("s5", s5only), ("s20f", s20f), ("s20n", s20n)):
    ax.scatter([r["lon"] for r in rows], [r["lat"] for r in rows], **STY[key])

cities = [("Sacramento", -121.472, 38.577, "left", 0.14, 0.13), ("Fresno", -119.773, 36.748, "left", 0.15, -0.02),
          ("Bakersfield", -119.02, 35.37, "left", 0.15, 0.06), ("Los Angeles", -118.232, 34.049, "right", -0.13, 0.36),
          ("San Diego", -117.151, 32.719, "right", -0.14, -0.03)]
for nm, x, y, ha, dx, dy in cities:
    ax.plot(x, y, marker="s", ms=6.5, mfc=H.INK, mec="white", mew=0.8, zorder=7)
    ax.text(x + dx, y + dy, nm, fontsize=19, ha=ha, va="center", color=H.INK, zorder=8,
            bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none", alpha=0.8))

def callout(xy, txt, xytext, ha="left", va="center", relpos=(0.5, 0.5), box=False):
    ax.annotate(txt, xy=xy, xytext=xytext, fontsize=18.5, ha=ha, va=va, color=H.INK, zorder=9,
                linespacing=1.15, arrowprops=dict(arrowstyle="-", color=H.SLATE, lw=1.3, shrinkA=4, shrinkB=9,
                                                  relpos=relpos),
                bbox=dict(boxstyle="square,pad=0.12", fc="white", ec="none", alpha=0.9) if box else None)
best = {}
for r in S:
    if r["best"] is not None:
        best[(r["utility"], r["station"].upper())] = r
gd = [best[k] for k in (("SCE", "GARNET"), ("SCE", "DEVERS")) if k in best]
if len(gd) == 2:
    lo, hi = sorted(round(r["best"]) for r in gd)
    callout((gd[0]["lon"], gd[0]["lat"]), f"Garnet and\nDevers (SCE):\n{lo} to {hi} MW", (-116.0, 33.0),
            relpos=(0.0, 1.0), box=True)
pa = best.get(("PG&E", "PARADISE"))
if pa and pa["s20"] and not pa["flag"]:
    callout((pa["lon"], pa["lat"]), f"Paradise (PG&E): {round(pa['best'])} MW,\nno published grid need",
            (-120.0, 41.25), relpos=(0.0, 0.0))
sfo = [r for r in S if r["utility"] == "PG&E" and r["s20"] and r["lat"] > 37.7 and r["lon"] < -122.2
       and r["lat"] < 37.9 and "GROUP" in r["station"].upper()]
if sfo:
    lo, hi = round(min(r["best"] for r in sfo)), round(max(r["best"] for r in sfo))
    tail = "all with published\ngrid needs" if all(r["flag"] for r in sfo) else "some with published\ngrid needs"
    ref = max(sfo, key=lambda r: r["best"])
    callout((ref["lon"], ref["lat"]), f"San Francisco and\nOakland bank groups\n(PG&E): {lo} to {hi} MW,\n{tail}",
            (-125.3, 36.3), "left")

ax.text(-125.25, 32.85, "No data for SDG&E, LADWP,\nSMUD or other utilities", fontsize=17.5, color=H.SLATE,
        ha="left", va="center", linespacing=1.15, zorder=9)

# right panel: legend with the counts as headline numbers
px = MW / FW + 0.018
fig.text(px, 0.985, "Lowest margin at each\nsite's best bank, every\nyear 2026 to 2030",
         fontsize=23, va="top", ha="left", color=H.INK, linespacing=1.2)
rows = [(H.S20, "fill", len(s20n), "keep at least 25 MW,\nno published grid need"),
        (H.S20, "ring", len(s20f), "keep at least 25 MW,\npublished grid need"),
        (H.S5, "fill", len(s5only), "keep 6.25 to 25 MW"),
        (H.DOT, "dot", len(other), "keep less than 6.25 MW,\nor have no usable value")]
y = 0.765
for col, kind, n, txt in rows:
    mx = px + 0.02
    if kind == "fill":
        fig.add_artist(plt.Line2D([mx], [y], marker="o", ms=17 if col == H.S20 else 12, mfc=col,
                                  mec=H.EDGE, mew=0.9 if col == H.S20 else 0.6, transform=fig.transFigure))
    elif kind == "ring":
        fig.add_artist(plt.Line2D([mx], [y], marker="o", ms=17, mfc="white", mec=col, mew=2.6,
                                  transform=fig.transFigure))
    else:
        fig.add_artist(plt.Line2D([mx], [y], marker="o", ms=7, mfc=col, mec=col, mew=0, transform=fig.transFigure))
    fig.text(px + 0.047, y, f"{n:,}", fontsize=40, va="center", ha="left", color=H.INK)
    fig.text(px + 0.047, y - 0.042, txt, fontsize=19.5, va="top", ha="left", color=H.INK, linespacing=1.15)
    y -= 0.158
fig.text(px, 0.02, f"{len(s20)} sites pass the 20 MW screen\nand {len(s20) + len(s5only)} pass the 5 MW screen.",
         fontsize=19.5, va="bottom", ha="left", color=H.SLATE, linespacing=1.2)
H.save(fig, "fig_map.png")

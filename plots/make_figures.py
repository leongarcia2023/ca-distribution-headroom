#!/usr/bin/env python3
"""Draw all six poster figures into figures/ at their printed size (200 dpi).

python plots/make_figures.py                                   # September 9, 2026 snapshot
HEADROOM_DATA=data/published/CA python plots/make_figures.py   # a fresh pipeline run

Label positions were placed by hand for the snapshot. After a fresh run, look at each figure
before using it.
"""
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
for script in ("fig_diagrams.py", "fig_coverage.py", "fig_survival.py", "fig_map.py", "fig_topsites.py"):
    runpy.run_path(str(HERE / script), run_name="__main__")
    print("drew", script)

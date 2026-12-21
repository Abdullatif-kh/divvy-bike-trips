"""A day in Chicago: departures per hour on the map (GIF)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import os, io
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image
from maputil import *
from prep import load

OUT = str(ROOT / "figures" / "analysis"); os.makedirs(OUT, exist_ok=True)
t, n = load()
nodes = nodes_df()
base, ext = get_base(fade=0.50)
ndays = t.day.nunique()
dep = t.groupby(["from_station_name", "hour"]).size().unstack(fill_value=0) / ndays          # trips per day per station per hour
cas = t.groupby("from_station_name").casual.mean()
nn = nodes.merge(dep.reset_index().rename(columns={"from_station_name": "name"}), on="name", how="left").merge(cas.rename("casual_share").reset_index().rename(columns={"from_station_name": "name"}), on="name", how="left")
nn = nn.dropna(subset=["casual_share"])
tot = t.groupby("hour").size() / ndays
cm = LinearSegmentedColormap.from_list("tc", ["#1f5fa8", "#9fb7d6", "#e6e6e6", "#f2b36b", "#e8590c"])
frames = []
W = 6.4
for h in range(24):
    fig = plt.figure(figsize=(W, W / RATIO + 1.1), dpi=110)
    ax = fig.add_axes([0, 0.16, 1, 0.84])
    ax.imshow(base, extent=ext, origin="upper", interpolation="lanczos"); setup_ax(ax); ax.axis("off")
    q = nn.sort_values(h)
    ax.scatter(q.x, q.y, s=3 + q[h].fillna(0) * 55, c=q.casual_share, cmap=cm, vmin=0.05, vmax=0.85, edgecolor="#222", linewidth=0.3, alpha=0.88, zorder=4)
    ax.text(X0 + 700, Y1 - 900, f"{h:02d}:00", fontsize=26, fontweight="bold", color="#111", va="top", bbox=dict(fc="white", ec="none", alpha=0.8, pad=3), zorder=9)
    ax.text(X0 + 700, Y1 - 4300, "orange = tourists" + chr(10) + "blue = commuters", fontsize=8, color="#111", va="top", bbox=dict(fc="white", ec="none", alpha=0.8, pad=2), zorder=9)
    ax.text(X1 - 300, Y1 - 300, "Map data " + chr(169) + " OpenStreetMap contributors", fontsize=4.5, ha="right", va="top", color="#444", zorder=9)
    bx = fig.add_axes([0.08, 0.03, 0.86, 0.10])
    bx.bar(range(24), tot.reindex(range(24), fill_value=0).values, color=["#555" if i != h else "#e8590c" for i in range(24)], width=0.8)
    bx.set_xticks([0, 6, 12, 18, 23]); bx.set_xticklabels(["0", "6", "12", "18", "23"], fontsize=7); bx.set_yticks([]); bx.spines[["top", "right", "left"]].set_visible(False)
    bx.set_title("trips per day, by hour of the day", fontsize=7, loc="left")
    buf = io.BytesIO(); fig.savefig(buf, format="png", facecolor="white"); plt.close(fig); buf.seek(0)
    frames.append(Image.open(buf).convert("P", palette=Image.ADAPTIVE))
frames[0].save(os.path.join(OUT, "07_A_Day_in_Chicago.gif"), save_all=True, append_images=frames[1:], duration=550, loop=0, optimize=True)
# also keep 4 still frames for slides
for h in (7, 8, 12, 17, 21):
    pass
print("gif done", os.path.getsize(os.path.join(OUT, "07_A_Day_in_Chicago.gif")) // 1024, "KB")

"""Presentation visuals on the Chicago map: before/after, tourists vs commuters, commuter tide."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
from maputil import *
from prep import load

OUT = str(ROOT / "figures" / "analysis"); os.makedirs(OUT, exist_ok=True)
base, ext = get_base()
nodes = nodes_df()
rt = top_routes(450)
pos = nodes.set_index("id")[["x", "y"]]
rt = rt[rt.from_station_id.isin(pos.index) & rt.to_station_id.isin(pos.index)]

COL = {305: "#1f77b4", 74: "#ff7f0e", 18: "#2ca02c", 15: "#d62728", 13: "#9467bd", 11: "#e377c2"}
nodes["color"] = nodes.community_size.map(COL).fillna("#9a9a9a")
nodes = nodes.sort_values("pr_trips")


def draw_graph(ax, on_map):
    if on_map:
        ax.imshow(base, extent=ext, origin="upper", zorder=0, interpolation="lanczos")
    else:
        ax.set_facecolor("#f7f7f7")
    for _, r in rt.iterrows():
        a, b = pos.loc[r.from_station_id], pos.loc[r.to_station_id]
        ax.plot([a.x, b.x], [a.y, b.y], color="#3a6ea5", lw=0.25 + r.n / 500, alpha=0.30, zorder=2, solid_capstyle="round")
    ax.scatter(nodes.x, nodes.y, s=10 + 50 * nodes.pr_trips, c=nodes.color, edgecolor="white", linewidth=0.5, alpha=0.88, zorder=3)
    setup_ax(ax)


# ---------------------------------------------------------------- 1. before / after
fig, axs = plt.subplots(1, 2, figsize=(2 * 8.4 * RATIO + 1.0, 9.6), dpi=200)
fig.subplots_adjust(left=0.07, right=0.995, top=0.91, bottom=0.07, wspace=0.10)
draw_graph(axs[0], False)
axs[0].set_title("BEFORE: only the graph", fontsize=13, fontweight="bold", loc="left")
axs[0].set_xticks([mx(v) for v in (-87.75, -87.70, -87.65, -87.60, -87.55)]); axs[0].set_xticklabels(["-87.75", "-87.70", "-87.65", "-87.60", "-87.55"], fontsize=7)
axs[0].set_yticks([my(v) for v in (41.75, 41.85, 41.95, 42.05)]); axs[0].set_yticklabels(["41.75", "41.85", "41.95", "42.05"], fontsize=7)
axs[0].set_xlabel("longitude", fontsize=8); axs[0].set_ylabel("latitude", fontsize=8)
axs[0].grid(color="#dddddd", lw=0.5)
draw_graph(axs[1], True); axs[1].axis("off")
axs[1].set_title("AFTER: on the real map of Chicago", fontsize=13, fontweight="bold", loc="left")
scale_bar(axs[1]); north_arrow(axs[1]); attribution(axs[1])
navy = nodes[nodes.name == "Streeter Dr & Grand Ave"].iloc[0]
axs[1].annotate("Navy Pier" + chr(10) + "station", xy=(navy.x, navy.y), xytext=(navy.x + 2200, navy.y + 4200), fontsize=8.5, fontweight="bold", ha="left",
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#555"), arrowprops=dict(arrowstyle="-", color="#222", lw=0.9), zorder=9)
fig.text(0.07, 0.015, "Each circle is a station (size = PageRank, colour = group). Every circle falls on its real place, so the graph and the station data are realistic.", fontsize=8.5, color="#333")
fig.savefig(os.path.join(OUT, "01_Before_After_Chicago.png"), facecolor="white"); plt.close(fig)
print("1 done")

# ---------------------------------------------------------------- 2. tourists vs commuters
t, n2 = load()
g = t.groupby("from_station_name").agg(n=("trip_id", "size"), casual=("casual", "mean")).reset_index().rename(columns={"from_station_name": "name"})
nn = nodes.merge(g, on="name", how="left")
cm = LinearSegmentedColormap.from_list("tc", ["#1f5fa8", "#9fb7d6", "#e6e6e6", "#f2b36b", "#e8590c"])
fig, ax = plt.subplots(figsize=(8.2 * RATIO + 0.2, 8.4), dpi=200)
fig.subplots_adjust(0, 0, 1, 0.955)
ax.imshow(base, extent=ext, origin="upper", zorder=0, interpolation="lanczos"); setup_ax(ax); ax.axis("off")
q = nn.dropna(subset=["n"]).sort_values("n")
sc = ax.scatter(q.x, q.y, s=6 + q.n / 22, c=q.casual, cmap=cm, vmin=0.05, vmax=0.85, edgecolor="#333", linewidth=0.35, alpha=0.92, zorder=4)
ax.set_title("Who rides where?" + chr(10) + "orange = tourists (casual riders), blue = commuters (members)", fontsize=10.5, fontweight="bold", loc="left")
LK = mx(-87.585)
for nm, ly, txt in [("Streeter Dr & Grand Ave", 41.912, "Navy Pier" + chr(10) + "80% tourists"), ("Shedd Aquarium", 41.866, "Shedd Aquarium" + chr(10) + "80% tourists"), ("Field Museum", 41.846, "Field Museum" + chr(10) + "82% tourists"),
                    ("Clinton St & Washington Blvd", 41.93, "Clinton & Washington" + chr(10) + "(train station)" + chr(10) + "only 9% tourists")]:
    r = nn[nn.name == nm].iloc[0]
    ax.annotate(txt, xy=(r.x, r.y), xytext=(LK, my(ly)), fontsize=7.4, fontweight="bold", ha="left", va="center",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#555"), arrowprops=dict(arrowstyle="-", color="#222", lw=0.8), zorder=9)
cax = fig.add_axes([0.08, 0.075, 0.30, 0.014]); cb = fig.colorbar(sc, cax=cax, orientation="horizontal"); cb.set_label("share of tourists among departures", fontsize=7); cb.ax.tick_params(labelsize=6)
ax.text(X0 + 700, Y0 + 5600, "Circle size = number of trips", fontsize=7, color="#222", zorder=9, bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.5))
scale_bar(ax); north_arrow(ax); attribution(ax)
fig.savefig(os.path.join(OUT, "02_Tourists_vs_Commuters_Map.png"), facecolor="white"); plt.close(fig)
print("2 done")

# ---------------------------------------------------------------- 3. commuter tide (morning vs evening)
def net(df):
    a = df.groupby("to_station_name").size(); b = df.groupby("from_station_name").size()
    x = pd.concat([a.rename("in"), b.rename("out")], axis=1).fillna(0); x["net"] = x["in"] - x["out"]; return x.reset_index().rename(columns={"index": "name"})
am = net(t[t.hour.isin([7, 8]) & (t.dow < 5)]); pm = net(t[t.hour.isin([16, 17]) & (t.dow < 5)])
div = LinearSegmentedColormap.from_list("div", ["#2166ac", "#9ecae1", "#f2f2f2", "#fdae61", "#c0392b"])
fig, axs = plt.subplots(1, 2, figsize=(2 * 8.4 * RATIO + 0.4, 10.0), dpi=200)
fig.subplots_adjust(left=0.005, right=0.995, top=0.935, bottom=0.085, wspace=0.03)
for ax, df, ttl in [(axs[0], am, "MORNING 7-9 am (Mon-Fri)"), (axs[1], pm, "EVENING 4-6 pm (Mon-Fri)")]:
    ax.imshow(base, extent=ext, origin="upper", zorder=0, interpolation="lanczos"); setup_ax(ax); ax.axis("off")
    m = nodes.merge(df, on="name", how="left").dropna(subset=["net"]); m = m.reindex(m.net.abs().sort_values().index)
    ax.scatter(m.x, m.y, s=5 + np.abs(m.net) * 0.22, c=m.net, cmap=div, vmin=-1500, vmax=1500, edgecolor="#333", linewidth=0.3, alpha=0.9, zorder=4)
    ax.set_title(ttl, fontsize=12, fontweight="bold", loc="left")
    scale_bar(ax); attribution(ax)
LK = mx(-87.598)
def lab(ax, nm, ly, txt):
    r = nodes[nodes.name == nm].iloc[0]
    ax.annotate(txt, xy=(r.x, r.y), xytext=(LK, my(ly)), fontsize=7.0, fontweight="bold", ha="left", va="center",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#555"), arrowprops=dict(arrowstyle="-", color="#222", lw=0.8), zorder=9)
lab(axs[0], "Franklin St & Monroe St", 41.905, "Offices:" + chr(10) + "+1,774 bikes in")
lab(axs[0], "Canal St & Adams St", 41.862, "Union Station:" + chr(10) + "1,131 bikes out")
lab(axs[1], "Franklin St & Monroe St", 41.905, "Offices:" + chr(10) + "2,237 bikes out")
lab(axs[1], "Canal St & Adams St", 41.862, "Union Station:" + chr(10) + "+715 bikes in")
cax = fig.add_axes([0.37, 0.045, 0.26, 0.012]); sm = plt.cm.ScalarMappable(cmap=div, norm=plt.Normalize(-1500, 1500)); cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
cb.set_label("red = more bikes arrive than leave   |   blue = more bikes leave than arrive", fontsize=8); cb.ax.tick_params(labelsize=7)
fig.savefig(os.path.join(OUT, "03_Commuter_Tide_Map.png"), facecolor="white"); plt.close(fig)
print("3 done")

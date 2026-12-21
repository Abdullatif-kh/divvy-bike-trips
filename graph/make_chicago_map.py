"""Draw the Divvy station network on a real map of Chicago (OpenStreetMap tiles)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import os, io, math, time
import numpy as np, pandas as pd, requests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle
from PIL import Image

HERE = str(ROOT / "graph")
OUT = str(ROOT / "figures" / "maps" / "Chicago_Divvy_Map_OSM.png"); os.makedirs(os.path.dirname(OUT), exist_ok=True)
Z = 14
TS = 256
LON0, LON1, LAT0, LAT1 = -87.785, -87.500, 41.730, 42.075
R = 6378137.0
mx = lambda lon: R * np.radians(lon)
my = lambda lat: R * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


def tile_xy(lon, lat, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def get_basemap():
    x0, y1 = tile_xy(LON0, LAT0, Z); x1, y0 = tile_xy(LON1, LAT1, Z)
    xs = range(int(x0), int(x1) + 1); ys = range(int(y0), int(y1) + 1)
    os.makedirs(os.path.join(HERE, "tiles"), exist_ok=True)
    img = Image.new("RGB", (len(xs) * TS, len(ys) * TS))
    s = requests.Session(); s.headers["User-Agent"] = "divvy-bike-trips-map/1.0 (github.com/Abdullatif-kh/divvy-bike-trips)"
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            f = os.path.join(HERE, "tiles", f"{Z}_{x}_{y}.png")
            if not os.path.exists(f):
                r = s.get(f"https://tile.openstreetmap.org/{Z}/{x}/{y}.png", timeout=30)
                r.raise_for_status(); open(f, "wb").write(r.content); time.sleep(0.35)
            img.paste(Image.open(f).convert("RGB"), (i * TS, j * TS))
    # mercator extent of the stitched image
    n = 2 ** Z
    def tx2lon(x): return x / n * 360 - 180
    def ty2lat(y): return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    ext = (mx(tx2lon(xs[0])), mx(tx2lon(xs[-1] + 1)), my(ty2lat(ys[-1] + 1)), my(ty2lat(ys[0])))
    return img, ext


base, ext = get_basemap()
nodes = pd.read_csv(os.path.join(HERE, "graph_nodes.csv")).dropna(subset=["lat", "lon"]).copy()
nodes["x"], nodes["y"] = mx(nodes.lon), my(nodes.lat)

# groups: the 6 biggest groups get a colour, all small groups are grey
big = nodes[nodes.community_size >= 5].groupby("community").size().sort_values(ascending=False)
GROUPS = [  # size, label, colour
    (305, "Downtown and the central city", "#1f77b4"),
    (74, "North side (Lakeview, Uptown)", "#ff7f0e"),
    (18, "Hyde Park (University of Chicago)", "#2ca02c"),
    (15, "Far north side (Lincoln Sq. to Loyola)", "#d62728"),
    (13, "Evanston (Northwestern University)", "#9467bd"),
    (11, "Rogers Park", "#e377c2"),
]
full_sizes = pd.read_csv(os.path.join(HERE, "graph_nodes.csv")).groupby("community").size()
col = {}
for size, label, c in GROUPS:
    cid = full_sizes[full_sizes == size].index[0]
    col[cid] = c
nodes["color"] = nodes.community.map(col).fillna("#9a9a9a")
nodes["grey"] = ~nodes.community.isin(col)

# busiest routes (from the trips file, same cleaning as the notebook)
t = pd.read_csv(str(ROOT / "data" / "Divvy_Trips_2019_07.csv"), usecols=["from_station_id", "to_station_id", "tripduration"])
t["d"] = t.tripduration.astype(str).str.replace(",", "").astype(float)
t = t[(t.d >= 60) & (t.d <= 86400) & (t.from_station_id != t.to_station_id)]
rt = t.groupby(["from_station_id", "to_station_id"]).size().reset_index(name="n").sort_values("n", ascending=False).head(450)
pos = nodes.set_index("id")[["x", "y"]]
rt = rt[rt.from_station_id.isin(pos.index) & rt.to_station_id.isin(pos.index)]

ratio = (mx(LON1) - mx(LON0)) / (my(LAT1) - my(LAT0))
fig, ax = plt.subplots(figsize=(11.6 * ratio, 11.6), dpi=300)
ax.imshow(np.asarray(base), extent=ext, origin="upper", zorder=0, interpolation="lanczos")
ax.add_patch(Rectangle((ext[0], ext[2]), ext[1] - ext[0], ext[3] - ext[2], color="white", alpha=0.42, zorder=1, lw=0))  # fade the base map
for _, r in rt.iterrows():
    a, b = pos.loc[r.from_station_id], pos.loc[r.to_station_id]
    ax.plot([a.x, b.x], [a.y, b.y], color="#3a6ea5", lw=0.25 + r.n / 500, alpha=0.30, zorder=2, solid_capstyle="round")
g = nodes[nodes.grey].sort_values("pr_trips")
c = nodes[~nodes.grey].sort_values("pr_trips")
size = lambda d: 10 + 52 * d.pr_trips
ax.scatter(g.x, g.y, s=size(g), c=g.color, edgecolor="white", linewidth=0.5, alpha=0.85, zorder=3)
ax.scatter(c.x, c.y, s=size(c), c=c.color, edgecolor="white", linewidth=0.6, alpha=0.88, zorder=4)

ax.set_xlim(mx(LON0), mx(LON1)); ax.set_ylim(my(LAT0), my(LAT1)); ax.set_aspect("equal"); ax.axis("off")

def callout(text, x, y, dx, dy, ha="left"):
    ax.annotate(text, xy=(x, y), xytext=(x + dx, y + dy), fontsize=9.5, fontweight="bold", color="#222", ha=ha, va="center", zorder=9,
                bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#555", lw=0.8),
                arrowprops=dict(arrowstyle="-", color="#333", lw=1.0, shrinkA=0, shrinkB=2, connectionstyle="arc3"))

navy = nodes[nodes.name == "Streeter Dr & Grand Ave"].iloc[0]
callout("Navy Pier station", navy.x, navy.y, 4300, 600)
hp = nodes[nodes.community_size == 18]
callout("Hyde Park", hp.x.mean(), hp.y.mean(), 4600, -800)
nu = nodes[nodes.community_size == 13]
callout("Northwestern University", nu.x.mean(), nu.y.mean(), 3500, 1500)

# legend
lx, ly = mx(LON0) + 1100, my(LAT0) + 800
from matplotlib.lines import Line2D
handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=c_, markersize=8.5, markeredgecolor="white", label=f"{lab}  ({sz} stations)") for sz, lab, c_ in GROUPS]
handles.append(Line2D([0], [0], marker="o", color="w", markerfacecolor="#9a9a9a", markersize=8.5, markeredgecolor="white", label="162 small groups (1 to 4 stations)"))
leg = ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.005, 0.005), fontsize=7.6, frameon=True, framealpha=0.94, edgecolor="#999",
                title="Station groups (Label Propagation)\nCircle size = PageRank", title_fontsize=8, borderpad=0.7, labelspacing=0.55)
leg.set_zorder(10); leg._legend_box.align = "left"

# north arrow and 2 km scale bar (bottom right, over the lake)
nx_, ny_ = mx(LON1) - 1500, my(LAT0) + 4300
ax.add_patch(FancyArrowPatch((nx_, ny_), (nx_, ny_ + 2300), arrowstyle="-|>", mutation_scale=22, color="#1b3a57", lw=2, zorder=9))
ax.text(nx_, ny_ + 2500, "N", ha="center", va="bottom", fontsize=13, fontweight="bold", color="#1b3a57", zorder=9)
k = 1 / math.cos(math.radians(41.88))            # mercator metres on the screen for 1 real metre
sx0 = mx(LON1) - 1500 - 2000 * k; sy = my(LAT0) + 1500
ax.plot([sx0, sx0 + 2000 * k], [sy, sy], color="#1b3a57", lw=2.4, zorder=9, solid_capstyle="butt")
for xx in (sx0, sx0 + 2000 * k):
    ax.plot([xx, xx], [sy - 160, sy + 160], color="#1b3a57", lw=2, zorder=9)
ax.text(sx0 + 1000 * k, sy + 380, "2 km", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#1b3a57", zorder=9)
ax.text(mx(LON1) - 250, my(LAT1) - 350, "Map data \u00a9 OpenStreetMap contributors", fontsize=5.8, color="#444", ha="right", va="top", zorder=9,
        bbox=dict(fc="white", ec="none", alpha=0.7, pad=1.2))
fig.subplots_adjust(0, 0, 1, 1)
fig.savefig(OUT, dpi=300, facecolor="white")
print("saved", OUT, Image.open(OUT).size)

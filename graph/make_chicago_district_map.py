"""Divvy stations on a map of Chicago coloured by districts (City of Chicago community areas, grouped into districts)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import os, json, math, time
import numpy as np, pandas as pd, requests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Polygon as MPoly, FancyArrowPatch
from PIL import Image

HERE = str(ROOT / "graph")
OUT = str(ROOT / "figures" / "maps" / "Chicago_Divvy_Map_Districts.png"); os.makedirs(os.path.dirname(OUT), exist_ok=True)
Z, TS = 13, 256
LON0, LON1, LAT0, LAT1 = -87.95, -87.50, 41.625, 42.045
R = 6378137.0
mx = lambda lon: R * np.radians(lon)
my = lambda lat: R * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


def tile_xy(lon, lat, z):
    n = 2 ** z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def water_mask():
    """Lake Michigan from the OpenStreetMap tiles (water has one colour in the standard style)."""
    x0, y1 = tile_xy(LON0, LAT0, Z); x1, y0 = tile_xy(LON1, LAT1, Z)
    xs = range(int(x0), int(x1) + 1); ys = range(int(y0), int(y1) + 1)
    os.makedirs(os.path.join(HERE, "tiles"), exist_ok=True)
    img = Image.new("RGB", (len(xs) * TS, len(ys) * TS))
    s = requests.Session(); s.headers["User-Agent"] = "divvy-bike-trips-map/1.0 (github.com/Abdullatif-kh/divvy-bike-trips)"
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            f = os.path.join(HERE, "tiles", f"{Z}_{x}_{y}.png")
            if not os.path.exists(f):
                r = s.get(f"https://tile.openstreetmap.org/{Z}/{x}/{y}.png", timeout=30); r.raise_for_status()
                open(f, "wb").write(r.content); time.sleep(0.35)
            img.paste(Image.open(f).convert("RGB"), (i * TS, j * TS))
    a = np.asarray(img).astype(int)
    water = (np.abs(a - np.array([170, 211, 223])).sum(axis=2) < 14)
    from scipy import ndimage
    lab, num = ndimage.label(water)
    sizes = ndimage.sum(water, lab, range(1, num + 1))
    water = lab == (1 + int(np.argmax(sizes)))                # the biggest water body = Lake Michigan
    n = 2 ** Z
    tx2lon = lambda x: x / n * 360 - 180
    ty2lat = lambda y: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    ext = (mx(tx2lon(xs[0])), mx(tx2lon(xs[-1] + 1)), my(ty2lat(ys[-1] + 1)), my(ty2lat(ys[0])))
    return water, ext


DISTRICTS = {  # name: (community area numbers, colour)
    "O'Hare": ([76], "#b9aa45"),
    "Far Northwest Side": ([9, 10, 11, 12, 13, 15, 16, 17, 18, 19], "#c26b6b"),
    "North Lincoln": ([2, 4, 14], "#4f86c6"),
    "Rogers Park": ([1], "#9cc3e6"),
    "Uptown": ([3, 77], "#6a9fdc"),
    "Lakeview-North Center": ([5, 6], "#d3df86"),
    "Lincoln Park-Old Town": ([7], "#d8c389"),
    "Logan-Bucktown": ([20, 21, 22], "#b3c968"),
    "Near North": ([8], "#e07db8"),
    "Loop": ([32], "#c24fb2"),
    "Wicker Park": ([23, 24], "#6fcfd1"),
    "Near West Side": ([28], "#45b3b8"),
    "Far West Side": ([25, 26, 27, 29, 30], "#a8d26b"),
    "Pilsen": ([31], "#8fd0e2"),
    "Near South": ([33], "#cf8bd6"),
    "Bridgeport-Chinatown": ([34, 59, 60, 61], "#e6a85c"),
    "Bronzeville": ([35, 36, 37, 38], "#68b86e"),
    "Hyde Park": ([39, 40, 41, 42], "#3f9a57"),
    "Southwest Side": ([56, 57, 58, 62, 63, 64, 65, 66, 67, 68], "#e48b58"),
    "Chatham-South Shore": ([43, 44, 45, 47, 48, 49, 69], "#58ab52"),
    "Far Southwest Side": ([70, 71, 72, 73, 74, 75], "#4db3a2"),
    "Far Southeast Side": ([46, 50, 51, 52, 53, 54, 55], "#8c80d9"),
}
assert sorted(n for v, _ in DISTRICTS.values() for n in v) == list(range(1, 78))
area2dist = {n: d for d, (v, _) in DISTRICTS.items() for n in v}

gj = json.load(open(os.path.join(HERE, "community_areas.geojson"), encoding="utf-8"))
rings = {d: [] for d in DISTRICTS}
for f in gj["features"]:
    d = area2dist[int(f["properties"]["area_numbe"])]
    geom = f["geometry"]
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        ring = np.array(poly[0])
        rings[d].append(np.column_stack([mx(ring[:, 0]), my(ring[:, 1])]))


def centroid(r):
    x, y = r[:, 0], r[:, 1]
    a = x[:-1] * y[1:] - x[1:] * y[:-1]; A = a.sum() / 2
    return ((x[:-1] + x[1:]) * a).sum() / (6 * A), ((y[:-1] + y[1:]) * a).sum() / (6 * A), abs(A)


water, wext = water_mask()
ratio = (mx(LON1) - mx(LON0)) / (my(LAT1) - my(LAT0))
fig, ax = plt.subplots(figsize=(11.6 * ratio, 11.6), dpi=300)
ax.set_facecolor("#555555")
bg = np.zeros(water.shape + (4,), dtype=float)
bg[water] = (0.82, 0.91, 0.94, 1); bg[~water] = (0.33, 0.33, 0.33, 1)
ax.imshow(bg, extent=wext, origin="upper", zorder=0, interpolation="nearest")
for d, (nums, colr) in DISTRICTS.items():
    for r in rings[d]:
        ax.add_patch(MPoly(r, closed=True, fc=colr, ec=colr, lw=0.3, zorder=1))
for d in DISTRICTS:                                 # district borders: thin dark outline around every community area of the district
    for r in rings[d]:
        ax.plot(r[:, 0], r[:, 1], color="#2b2b2b", lw=0.18, alpha=0.5, zorder=2)

nodes = pd.read_csv(os.path.join(HERE, "graph_nodes.csv")).dropna(subset=["lat", "lon"]).copy()
nodes["x"], nodes["y"] = mx(nodes.lon), my(nodes.lat)
t = pd.read_csv(str(ROOT / "data" / "Divvy_Trips_2019_07.csv"), usecols=["from_station_id", "to_station_id", "tripduration"])
t["d"] = t.tripduration.astype(str).str.replace(",", "").astype(float)
t = t[(t.d >= 60) & (t.d <= 86400) & (t.from_station_id != t.to_station_id)]
rt = t.groupby(["from_station_id", "to_station_id"]).size().reset_index(name="n").sort_values("n", ascending=False).head(450)
pos = nodes.set_index("id")[["x", "y"]]
rt = rt[rt.from_station_id.isin(pos.index) & rt.to_station_id.isin(pos.index)]
for _, r in rt.iterrows():
    a, b = pos.loc[r.from_station_id], pos.loc[r.to_station_id]
    ax.plot([a.x, b.x], [a.y, b.y], color="white", lw=0.25 + r.n / 600, alpha=0.38, zorder=3, solid_capstyle="round")
n_ = nodes.sort_values("pr_trips")
ax.scatter(n_.x, n_.y, s=8 + 46 * n_.pr_trips, c="white", edgecolor="#1f1f1f", linewidth=0.55, alpha=0.93, zorder=4)

# district names
OUT_LABELS = {"Lincoln Park-Old Town": 41.9395, "Near North": 41.9025, "Loop": 41.8755, "Near South": 41.8515}
for d, (nums, colr) in DISTRICTS.items():
    cx, cy, A = max((centroid(r) for r in rings[d]), key=lambda c: c[2])
    if d in OUT_LABELS:
        ax.annotate(d, xy=(cx, cy), xytext=(mx(-87.574), my(OUT_LABELS[d])), fontsize=7.2, fontweight="bold", color="#111", ha="left", va="center", zorder=8,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=colr, lw=1.4),
                    arrowprops=dict(arrowstyle="-", color="#222", lw=0.7, shrinkA=0, shrinkB=0))
        continue
    ax.text(cx, cy, d.replace("-", "-\n").replace(" Side", "\nSide") if len(d) > 15 else d, ha="center", va="center", fontsize=6.4, fontweight="bold", color="#111",
            zorder=6, path_effects=[pe.withStroke(linewidth=2.0, foreground=(1, 1, 1, 0.75))])

ax.set_xlim(mx(LON0), mx(LON1)); ax.set_ylim(my(LAT0), my(LAT1)); ax.set_aspect("equal"); ax.axis("off")
navy = nodes[nodes.name == "Streeter Dr & Grand Ave"].iloc[0]
ax.annotate("Navy Pier station", xy=(navy.x, navy.y), xytext=(mx(-87.574), my(41.9205)), fontsize=9, fontweight="bold", ha="left", va="center", zorder=9,
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#555", lw=0.8), arrowprops=dict(arrowstyle="-", color="#111", lw=1.0, shrinkB=3))
ax.text(mx(LON0) + 1500, my(LAT0) + 2600, "Circles = Divvy stations (size = PageRank)\nWhite lines = 450 busiest routes", fontsize=7.4, color="white", ha="left", va="bottom", zorder=9,
        bbox=dict(boxstyle="round,pad=0.4", fc="#2b2b2b", ec="#aaa", lw=0.6, alpha=0.9))
nx_, ny_ = mx(LON1) - 2200, my(LAT1) - 9000
ax.add_patch(FancyArrowPatch((nx_, ny_), (nx_, ny_ + 2400), arrowstyle="-|>", mutation_scale=20, color="#1b3a57", lw=2, zorder=9))
ax.text(nx_, ny_ + 2600, "N", ha="center", va="bottom", fontsize=12, fontweight="bold", color="#1b3a57", zorder=9)
k = 1 / math.cos(math.radians(41.85))
sx1 = mx(LON1) - 1500; sx0 = sx1 - 4000 * k; sy = my(LAT1) - 4000
ax.plot([sx0, sx1], [sy, sy], color="white", lw=2.4, zorder=9, solid_capstyle="butt")
for xx in (sx0, sx1):
    ax.plot([xx, xx], [sy - 180, sy + 180], color="white", lw=2, zorder=9)
ax.text((sx0 + sx1) / 2, sy + 330, "4 km", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="white", zorder=9, path_effects=[pe.withStroke(linewidth=2, foreground="#333")])
ax.text(mx(LON1) - 200, my(LAT0) + 250, "Districts: City of Chicago Data Portal (community areas, grouped by us). Lake: \u00a9 OpenStreetMap contributors",
        fontsize=5.4, color="#ddd", ha="right", va="bottom", zorder=9)
fig.subplots_adjust(0, 0, 1, 1)
fig.savefig(OUT, dpi=300, facecolor="#555555")
print("saved", OUT, Image.open(OUT).size)

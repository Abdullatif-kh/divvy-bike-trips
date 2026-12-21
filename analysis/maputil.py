"""Shared helpers for the presentation maps (OpenStreetMap tiles are downloaded once into graph/tiles)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import os, math
import numpy as np, pandas as pd
from PIL import Image

HERE = str(ROOT / "graph")
Z, TS = 14, 256
LON0, LON1, LAT0, LAT1 = -87.785, -87.535, 41.730, 42.075
R = 6378137.0
mx = lambda lon: R * np.radians(lon)
my = lambda lat: R * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
X0, X1, Y0, Y1 = mx(LON0), mx(LON1), my(LAT0), my(LAT1)
RATIO = (X1 - X0) / (Y1 - Y0)


def tile_xy(lon, lat, z):
    n = 2 ** z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def get_base(fade=0.42):
    x0, y1 = tile_xy(LON0, LAT0, Z); x1, y0 = tile_xy(LON1, LAT1, Z)
    xs = range(int(x0), int(x1) + 1); ys = range(int(y0), int(y1) + 1)
    img = Image.new("RGB", (len(xs) * TS, len(ys) * TS))
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            f = os.path.join(HERE, "tiles", f"{Z}_{x}_{y}.png")
            if not os.path.exists(f):                       # download once, then reuse the cache
                import requests, time
                os.makedirs(os.path.dirname(f), exist_ok=True)
                r = requests.get(f"https://tile.openstreetmap.org/{Z}/{x}/{y}.png", timeout=30,
                                 headers={"User-Agent": "divvy-bike-trips-map/1.0 (github.com/Abdullatif-kh/divvy-bike-trips)"})
                r.raise_for_status(); open(f, "wb").write(r.content); time.sleep(0.35)
            img.paste(Image.open(f).convert("RGB"), (i * TS, j * TS))
    n = 2 ** Z
    tx2lon = lambda x: x / n * 360 - 180
    ty2lat = lambda y: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    ext = (mx(tx2lon(xs[0])), mx(tx2lon(xs[-1] + 1)), my(ty2lat(ys[-1] + 1)), my(ty2lat(ys[0])))
    a = np.asarray(img).astype(float)
    a = a * (1 - fade) + 255 * fade                      # fade the base map so the data is easy to see
    return a.astype(np.uint8), ext


def nodes_df():
    n = pd.read_csv(os.path.join(HERE, "graph_nodes.csv")).dropna(subset=["lat", "lon"]).copy()
    n["x"], n["y"] = mx(n.lon), my(n.lat)
    return n


def top_routes(k=450):
    t = pd.read_csv(str(ROOT / "data" / "Divvy_Trips_2019_07.csv"), usecols=["from_station_id", "to_station_id", "tripduration"])
    t["d"] = t.tripduration.astype(str).str.replace(",", "").astype(float)
    t = t[(t.d >= 60) & (t.d <= 86400) & (t.from_station_id != t.to_station_id)]
    return t.groupby(["from_station_id", "to_station_id"]).size().reset_index(name="n").sort_values("n", ascending=False).head(k)


def setup_ax(ax):
    ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_aspect("equal")


def scale_bar(ax, color="#1b3a57"):
    k = 1 / math.cos(math.radians(41.88))
    sx1 = X1 - 1200; sx0 = sx1 - 2000 * k; sy = Y0 + 1300
    ax.plot([sx0, sx1], [sy, sy], color=color, lw=2.2, zorder=9, solid_capstyle="butt")
    for xx in (sx0, sx1):
        ax.plot([xx, xx], [sy - 150, sy + 150], color=color, lw=1.8, zorder=9)
    ax.text((sx0 + sx1) / 2, sy + 330, "2 km", ha="center", va="bottom", fontsize=8, fontweight="bold", color=color, zorder=9)


def north_arrow(ax, color="#1b3a57"):
    from matplotlib.patches import FancyArrowPatch
    nx_, ny_ = X1 - 1500, Y0 + 3900
    ax.add_patch(FancyArrowPatch((nx_, ny_), (nx_, ny_ + 2000), arrowstyle="-|>", mutation_scale=18, color=color, lw=1.8, zorder=9))
    ax.text(nx_, ny_ + 2150, "N", ha="center", va="bottom", fontsize=11, fontweight="bold", color=color, zorder=9)


def attribution(ax):
    ax.text(X1 - 200, Y1 - 300, "Map data " + chr(169) + " OpenStreetMap contributors", fontsize=5.5, color="#444", ha="right", va="top", zorder=9,
            bbox=dict(fc="white", ec="none", alpha=0.7, pad=1.2))

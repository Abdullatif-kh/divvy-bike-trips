"""Presentation charts: holiday test, July calendar, Hyde Park July vs October."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from prep import load
OUT = str(ROOT / "figures" / "analysis"); os.makedirs(OUT, exist_ok=True)
NL = chr(10)
t, n = load()
days = pd.date_range("2019-07-01", "2019-07-31")

# ---------------- 1. holiday test (July 4 vs normal Thursdays)
areas = [("Downtown offices" + NL + "and train stations", {"Clinton St & Washington Blvd", "Clinton St & Madison St", "Canal St & Adams St", "Canal St & Madison St", "Franklin St & Monroe St"}),
         ("Hyde Park" + NL + "(University of Chicago area)", set(n[n.community_size == 18].name)),
         ("North side" + NL + "(Lakeview, Uptown)", set(n[n.community_size == 74].name)),
         ("Navy Pier", {"Streeter Dr & Grand Ave"}),
         ("Museum Campus" + NL + "(Shedd, Adler)", {"Shedd Aquarium", "Adler Planetarium"})]
vals = []
for lab, nm in areas:
    d = t[t.from_station_name.isin(nm)].groupby("day").size().reindex(days, fill_value=0)
    thu = d[(days.dayofweek == 3) & (days != "2019-07-04")].mean()
    vals.append((lab, d["2019-07-04"] / thu - 1, d["2019-07-04"], round(thu)))
fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
cols = ["#2166ac" if v[1] < -0.2 else ("#9a9a9a" if abs(v[1]) < 0.2 else "#e8590c") for v in vals]
bars = ax.bar([v[0] for v in vals], [v[1] * 100 for v in vals], color=cols, width=0.62)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v[1] * 100 + (6 if v[1] >= 0 else -6), f"{v[1]*100:+.0f}%" + NL + f"({v[2]} vs {v[3]} trips)", ha="center", va="bottom" if v[1] >= 0 else "top", fontsize=9, fontweight="bold")
ax.axhline(0, color="#333", lw=1)
ax.set_ylim(-125, 140); ax.set_ylabel("change of trips on July 4 (a Thursday holiday)" + NL + "compared with the other 3 Thursdays", fontsize=9)
ax.set_title("The holiday test: what is each area used for?", fontsize=14, fontweight="bold", loc="left")
ax.spines[["top", "right"]].set_visible(False); ax.tick_params(axis="x", labelsize=9)
fig.text(0.01, 0.01, "Offices stop on a holiday, tourist places double, Hyde Park does not change: people live and ride there every day.", fontsize=9, color="#333")
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(os.path.join(OUT, "04_Holiday_Test.png"), facecolor="white"); plt.close(fig)
print("holiday done", [(v[0].replace(NL, " "), round(v[1], 2)) for v in vals])

# ---------------- 2. July calendar (trips, weather, events)
w = pd.read_csv(str(ROOT / "analysis" / "weather_july2019.csv"), parse_dates=["day"]).set_index("day")
dc = t.groupby("day").size().reindex(days)
events = {"2019-07-04": "July 4" + NL + "fireworks", "2019-07-07": "waves," + NL + "cool, windy", "2019-07-12": "Taste of" + NL + "Chicago", "2019-07-18": "heavy rain",
          "2019-07-19": "Pitchfork" + NL + "+ heat wave", "2019-07-20": "Pitchfork" + NL + "+ heat", "2019-07-21": "Pitchfork," + NL + "rain", "2019-07-31": "busiest" + NL + "day"}
fig, ax = plt.subplots(figsize=(12, 7.4), dpi=200)
cmap = plt.get_cmap("YlGnBu"); lo, hi = 12000, 21000
first = days[0].dayofweek
for i, day in enumerate(days):
    pos = first + i; r, c = pos // 7, pos % 7
    v = dc[day]; frac = (v - lo) / (hi - lo)
    ax.add_patch(Rectangle((c, -r - 1), 0.96, 0.94, fc=cmap(frac), ec="white"))
    tc = "white" if frac > 0.55 else "#111"
    ax.text(c + 0.06, -r - 0.16, str(day.day), fontsize=9, fontweight="bold", color=tc, va="top")
    ax.text(c + 0.48, -r - 0.52, f"{v:,}", fontsize=12, fontweight="bold", color=tc, ha="center", va="center")
    ww = w.loc[day]; icons = []
    if ww.rain_mm >= 5: icons.append(f"rain {ww.rain_mm:.0f}mm")
    if ww.tmax_F >= 90: icons.append(f"{ww.tmax_F:.0f}F hot")
    ax.text(c + 0.48, -r - 0.78, "  ".join(icons), fontsize=6.8, color=tc, ha="center", va="center")
    key = day.strftime("%Y-%m-%d")
    if key in events:
        ax.text(c + 0.93, -r - 0.16, events[key], fontsize=6.4, color=tc, ha="right", va="top", style="italic")
for c, nm in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
    ax.text(c + 0.48, 0.12, nm, ha="center", fontsize=10, fontweight="bold")
ax.set_xlim(0, 7); ax.set_ylim(-5.2, 0.5); ax.axis("off")
ax.set_title("July 2019 in Divvy trips: weather and events show in the numbers", fontsize=14, fontweight="bold", loc="left")
sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(lo, hi)); cb = fig.colorbar(sm, ax=ax, orientation="horizontal", fraction=0.035, pad=0.02, aspect=40)
cb.set_label("trips per day", fontsize=8); cb.ax.tick_params(labelsize=7)
fig.savefig(os.path.join(OUT, "05_July_Calendar.png"), facecolor="white", bbox_inches="tight"); plt.close(fig)
print("calendar done")

# ---------------- 3. Hyde Park: July vs October
r = pd.read_csv(str(ROOT / "analysis" / "july_vs_october.csv"))
hp = r[r.area.str.startswith("Hyde")].set_index("period"); al = r[r.area == "All Divvy"].set_index("period")
idx_hp = hp.trips_per_day["October"] / hp.trips_per_day["July"] * 100; idx_all = al.trips_per_day["October"] / al.trips_per_day["July"] * 100
fig, axs = plt.subplots(1, 2, figsize=(11, 5.2), dpi=200, gridspec_kw={"width_ratios": [1, 1.1]})
b = axs[0].bar(["All of Chicago", "Hyde Park" + NL + "(University of Chicago)"], [idx_all, idx_hp], color=["#9a9a9a", "#800000"], width=0.55)
axs[0].axhline(100, color="#333", lw=1, ls="--"); axs[0].text(1.45, 102, "July = 100", fontsize=8, ha="right")
for bb, v in zip(b, [idx_all, idx_hp]): axs[0].text(bb.get_x() + bb.get_width() / 2, v + 2, f"{v:.0f}", ha="center", fontweight="bold", fontsize=12)
axs[0].set_ylim(0, 150); axs[0].set_title("Trips per day, October compared with July", fontsize=11, fontweight="bold", loc="left"); axs[0].spines[["top", "right"]].set_visible(False)
sh = [hp.trips_per_day["July"] / al.trips_per_day["July"] * 100, hp.trips_per_day["October"] / al.trips_per_day["October"] * 100]
b2 = axs[1].bar(["July" + NL + "(summer, few students)", "October" + NL + "(term time)"], sh, color=["#cfa3a3", "#800000"], width=0.5)
for bb, v in zip(b2, sh): axs[1].text(bb.get_x() + bb.get_width() / 2, v + 0.08, f"{v:.1f}%", ha="center", fontweight="bold", fontsize=12)
axs[1].set_ylim(0, 4); axs[1].set_title("Hyde Park's share of all Divvy trips", fontsize=11, fontweight="bold", loc="left"); axs[1].spines[["top", "right"]].set_visible(False)
fig.suptitle("Are students the reason for the crowd at the University of Chicago?", x=0.01, ha="left", fontsize=13.5, fontweight="bold")
fig.text(0.01, 0.01, "When all of Chicago fell by a third, Hyde Park grew by a third. Casual riders also fell from 27% to 16% (more members in term time).", fontsize=8.5, color="#333")
fig.tight_layout(rect=(0, 0.04, 1, 0.94)); fig.savefig(os.path.join(OUT, "06_HydePark_July_vs_October.png"), facecolor="white"); plt.close(fig)
print("hyde park done", round(idx_all), round(idx_hp), [round(x, 2) for x in sh])

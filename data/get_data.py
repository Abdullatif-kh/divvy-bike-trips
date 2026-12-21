"""Download the official Divvy files and prepare the two CSV files used by the project.

    python data/get_data.py

Writes next to this script:
    Divvy_Trips_2019_07.csv   all 557,315 trips that started in July 2019 (from the Q3 2019 file)
    Divvy_Stations.csv        station id, name, latitude, longitude, capacity (from the 2017 Q3/Q4 file)

Why a second file? The 2019 trip file has no coordinates, so the station coordinates come from the
2017 Q3/Q4 station list (585 stations). 94.1% of the July trips match a start and an end station there.

The data belongs to Divvy / Lyft Bikes and Scooters, LLC and is used under the Divvy Data License Agreement:
https://divvybikes.com/data-license-agreement . It is not stored in this repository (only a 1,000-row sample is).
"""
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = "https://divvy-tripdata.s3.amazonaws.com/"
TRIPS_ZIP, TRIPS_CSV = "Divvy_Trips_2019_Q3.zip", "Divvy_Trips_2019_Q3.csv"
STATIONS_ZIP, STATIONS_CSV = "Divvy_Trips_2017_Q3Q4.zip", "Divvy_Stations_2017_Q3Q4.csv"


def fetch(name, folder):
    dest = folder / name
    if dest.exists():
        print(f"already downloaded: {dest.name}")
        return dest
    print(f"downloading {BASE + name} ...")
    urllib.request.urlretrieve(BASE + name, dest)
    print(f"  saved {dest.stat().st_size / 1e6:.1f} MB")
    return dest


def prepare(trips_zip, stations_zip, out):
    with zipfile.ZipFile(trips_zip) as z, z.open(TRIPS_CSV) as f:
        trips = pd.read_csv(f)
    start = pd.to_datetime(trips["start_time"])
    july = trips[start.dt.month == 7]
    july.to_csv(out / "Divvy_Trips_2019_07.csv", index=False)
    print(f"Q3 2019 rows: {len(trips):,}   July 2019 rows: {len(july):,}")

    with zipfile.ZipFile(stations_zip) as z, z.open(STATIONS_CSV) as f:
        st = pd.read_csv(f)
    st = st[["id", "name", "latitude", "longitude", "dpcapacity"]]
    st = st.rename(columns={"id": "station_id", "dpcapacity": "capacity"})
    st.to_csv(out / "Divvy_Stations.csv", index=False)
    print(f"stations saved: {len(st)}")


if __name__ == "__main__":
    raw = HERE / "raw"
    raw.mkdir(exist_ok=True)
    prepare(fetch(TRIPS_ZIP, raw), fetch(STATIONS_ZIP, raw), HERE)
    print("done. The zip files in data/raw can be deleted.")

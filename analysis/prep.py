"""Load the July 2019 trips, clean them like the notebook, and add time and distance columns."""
from pathlib import Path
import pandas as pd, numpy as np
ROOT = Path(__file__).resolve().parents[1]
def load():
    t=pd.read_csv(str(ROOT / "data" / "Divvy_Trips_2019_07.csv"))
    t["d"]=t.tripduration.astype(str).str.replace(",","").astype(float)
    t=t[(t.d>=60)&(t.d<=86400)].copy()
    t["st"]=pd.to_datetime(t.start_time); t["et"]=pd.to_datetime(t.end_time)
    t["day"]=t.st.dt.normalize(); t["dow"]=t.st.dt.dayofweek; t["hour"]=t.st.dt.hour
    t["min"]=t.d/60; t["casual"]=(t.usertype=="Customer").astype(int)
    t["age"]=2019-pd.to_numeric(t.birthyear,errors="coerce"); t.loc[~t.age.between(10,90),"age"]=np.nan
    st=pd.read_csv(str(ROOT / "data" / "Divvy_Stations.csv"))
    t=t.merge(st[["station_id","latitude","longitude"]].rename(columns={"station_id":"from_station_id","latitude":"flat","longitude":"flon"}),on="from_station_id",how="left")
    t=t.merge(st[["station_id","latitude","longitude"]].rename(columns={"station_id":"to_station_id","latitude":"tlat","longitude":"tlon"}),on="to_station_id",how="left")
    R=6371.0
    p1,p2=np.radians(t.flat),np.radians(t.tlat); dl=np.radians(t.tlon-t.flon)
    a=np.sin((p2-p1)/2)**2+np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2
    t["km"]=2*R*np.arcsin(np.sqrt(a))
    nodes=pd.read_csv(str(ROOT / "graph" / "graph_nodes.csv"))
    return t,nodes

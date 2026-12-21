"""Rebuild the station graph from the CSV files (same steps as the notebook) and save one row per station."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import os, sys
# Spark 4 needs Java 17+. On Windows, HADOOP_HOME must contain bin\winutils.exe. Set both in your shell, or uncomment:
# os.environ["JAVA_HOME"] = r"C:\path\to\jdk-17"
# os.environ["HADOOP_HOME"] = r"C:\hadoop-3.3.0"
os.environ["PYSPARK_PYTHON"] = sys.executable
from pyspark.sql import SparkSession, functions as F, Window
from graphframes import GraphFrame

spark = (SparkSession.builder.master("local[6]").appName("map-export")
         .config("spark.driver.memory", "4g").config("spark.sql.shuffle.partitions", "24")
         .config("spark.jars.packages", "io.graphframes:graphframes-spark4_2.13:0.10.0").getOrCreate())
sc = spark.sparkContext; sc.setLogLevel("ERROR")
sc.setCheckpointDir(str(ROOT / "graph" / "ckpt"))
D = (ROOT / "data").as_uri() + "/"
raw = spark.read.option("header", True).csv(D + "Divvy_Trips_2019_07.csv")
trips = (raw.withColumn("duration_sec", F.regexp_replace("tripduration", ",", "").cast("double"))
         .withColumn("from_station_id", F.col("from_station_id").cast("int")).withColumn("to_station_id", F.col("to_station_id").cast("int"))
         .withColumn("round_trip", (F.col("from_station_id") == F.col("to_station_id")).cast("int"))
         .withColumn("is_customer", (F.col("usertype") == "Customer").cast("int")))
trips = trips.filter(F.col("duration_sec").between(60, 86400)).dropDuplicates(["trip_id"])
stations = spark.read.option("header", True).option("inferSchema", True).csv(D + "Divvy_Stations.csv")
dep = trips.groupBy(F.col("from_station_id").alias("id")).agg(F.count("*").alias("departures"), F.round(F.avg("is_customer"), 3).alias("customer_share"))
names = (trips.select(F.col("from_station_id").alias("id"), F.col("from_station_name").alias("name"))
         .union(trips.select(F.col("to_station_id").alias("id"), F.col("to_station_name").alias("name")))
         .where("id IS NOT NULL").groupBy("id").agg(F.max("name").alias("name")))
coords = stations.select(F.col("station_id").alias("id"), F.col("latitude").alias("lat"), F.col("longitude").alias("lon"), "capacity")
vertices = names.join(coords, "id", "left").join(dep, "id", "left").fillna({"departures": 0, "customer_share": 0.0}).cache()
moves = trips.filter("round_trip = 0").select(F.col("from_station_id").alias("src"), F.col("to_station_id").alias("dst"))
edges = moves.groupBy("src", "dst").agg(F.count("*").alias("trips"))
g = GraphFrame(vertices, edges)
print("vertices", vertices.count(), "edges", edges.count())
pr_routes = g.pageRank(resetProbability=0.15, maxIter=15).vertices.select("id", F.col("pagerank").alias("pr_routes"))
pr_trips = GraphFrame(vertices, moves).pageRank(resetProbability=0.15, maxIter=15).vertices.select("id", F.col("pagerank").alias("pr_trips"))
lpa = GraphFrame(vertices, edges.filter("trips >= 15")).labelPropagation(maxIter=10).select("id", F.col("label").alias("community"))
out = vertices.join(pr_routes, "id").join(pr_trips, "id").join(lpa, "id", "left").toPandas()
sizes = out.groupby("community").size().sort_values(ascending=False)
print("communities", len(sizes), "sizes", sizes.head(8).tolist())
out["community_size"] = out.community.map(sizes)
out.to_csv(str(ROOT / "graph" / "graph_nodes.csv"), index=False)
print("saved", len(out))

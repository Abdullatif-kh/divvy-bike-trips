<div align="center">

# Divvy bike trips: Hadoop, Spark, machine learning and graph analysis

**557,315 bike-share trips from one month in Chicago, taken through HDFS, Spark, a logistic-regression model and a PageRank analysis of the station network.**

A reference for anyone researching Divvy data: every step is a notebook cell with its output, every number below can be reproduced, and the limits are stated.

</div>

![The Divvy station network on a map of Chicago: circle size is PageRank, colour is the group a station belongs to](figures/maps/Chicago_Divvy_Map_OSM.png)

## Where this came from

This started as the group project of the course *CIT 3410, Data Scalability and Analytics* at the Islamic University of Madinah. The brief: pick a public dataset of 10,000 to 1,000,000 rows, store it in HDFS, process it with Spark, train a model with Spark MLlib, run a graph algorithm, and explain the results.

The course report had to stay short, so it simplified some explanations and left a few details out. The report itself is included, with names and personal details removed: [PDF](report/Divvy-Bike-Trips-Report.pdf) or [Word, editable](report/Divvy-Bike-Trips-Report.docx). This repository is the longer version: the full notebook with its outputs, every command and configuration file, and the reasoning behind each step. Divvy is still running and still publishing data, so I kept it as a reference for anyone who wants to start from a working, documented example.

## The data

**Divvy** is Chicago's bike-share system. It publishes one file of trips per month, with start and end time, start and end station, rider type and, in the older files, the rider's gender and birth year.

| | |
|---|---|
| Source | [divvy-tripdata.s3.amazonaws.com](https://divvy-tripdata.s3.amazonaws.com/index.html), described on the [Divvy system data page](https://divvybikes.com/system-data) |
| Files used | `Divvy_Trips_2019_Q3.zip` (July 2019 is cut out of it) and `Divvy_Trips_2017_Q3Q4.zip` (for station coordinates) |
| Size | 557,315 trips in July 2019, 12 columns, 74.5 MB; 585 stations |
| Licence | [Divvy Data License Agreement](https://divvybikes.com/data-license-agreement) |

**The data is not copied into this repository.** The licence is written for using the data in your own product or service, and I would rather not republish a stand-alone copy. One command downloads the official files and prepares exactly the two CSV files the notebook reads:

```bash
pip install pandas
python data/get_data.py
```

The output is byte-for-byte the files used in the project. [`data/sample_trips_1000.csv`](data/sample_trips_1000.csv) is a random sample of 1,000 trips if you only want to look at the columns first.

Why July 2019? One month fits the 10,000 to 1,000,000 row limit, among the months compared it had the most balanced rider mix (31.5% casual riders, which matters for a classifier), and the 2019 format has the columns the model and the graph need. Trips are the natural *edges* of a graph whose *nodes* are stations, and the rider type is a clear label for classification.

**If you want newer data**, note that since 2020 the monthly files use a different schema (`ride_id`, `rideable_type`, `member_casual`, start and end coordinates, no gender or birth year). The code here targets the 2019 schema, so newer files need a few renamed columns and different cleaning.

### What the quality check found

The first thing the notebook does is check the data, and the result was a pleasant surprise: **no duplicate trip ids and no missing values except `gender` (18.6%) and `birthyear` (18.05%)**, which are empty for many casual riders. The one oddity is that 240,553 durations are written with a thousands comma (`"1,214.0"`), so they load as text and need cleaning. We found that out while checking the file; it was not the reason Divvy was picked.

## What is in this repository

```
data/          get_data.py (downloads and prepares the data), sample_trips_1000.csv
hadoop/        COMMANDS.md (every command, step by step) and config/ (the five XML files)
notebook/      Divvy_Project.ipynb: Spark Core, Spark ML and the graph, with all outputs
models/        the two trained Spark ML pipelines (first and tuned)
graph/         station graph export, the OpenStreetMap map and the district map
analysis/      extra analysis: holidays, weather, commuters, tourists, a day on the map
report/        the course report (PDF and Word)
figures/       every chart and map shown in this README
```

## The four parts

| Part | Asked for | What was done |
|---|---|---|
| 1. Hadoop | Upload a large file with the command line, check replication, see how data is spread | 74.5 MB file in 32 MB blocks (3 blocks), `fsck`, the NameNode web page, then 3 DataNodes on one laptop, replication 3, and a test with 2 DataNodes stopped |
| 2. Spark Core | Load from HDFS, ETL (filter, group, aggregate), mean / max / count | Load, quality check, clean, join stations, group by, statistics with DataFrames and with RDDs, Spark SQL, charts, Parquet written back to HDFS |
| 3. Spark ML | Algorithm, pipeline, evaluation, explanation, scaling | Logistic regression that tells casual riders from members: AUC 0.928, a scaling test, and a random search |
| 4. Graph | Nodes and edges, PageRank or connected components, visualise | 610 stations, 69,816 routes, PageRank computed two ways, connected components, label propagation, maps |

## Part 1: Hadoop

The goal was to see HDFS work rather than just use it. The commands, in order, are in [`hadoop/COMMANDS.md`](hadoop/COMMANDS.md).

**Block size on purpose.** With the default 128 MB block a 74.5 MB file is one block, so there is nothing to see. Uploading with `-D dfs.blocksize=33554432` (32 MB) splits it into three blocks of 32 MB, 32 MB and 10.5 MB, which `hdfs fsck -files -blocks -locations` lists one by one.

**Three DataNodes, one laptop.** Hadoop's own method for a test cluster: copy the configuration folder, change only the data folder and the three ports in `hdfs-site.xml`, and start another DataNode with `hdfs --config <folder> datanode`. No virtual machine and nothing faked.

| DataNode | data folder | data / web / ipc port |
|---|---|---|
| 1 | `datanode` | 9866 / 9864 / 9867 |
| 2 | `datanode2` | 9876 / 9874 / 9877 |
| 3 | `datanode3` | 9886 / 9884 / 9887 |

(The data folders are inside `data/` of the Hadoop installation folder.)

After `hdfs dfs -setrep -w 3` every block reports `Live_repl=3`, the same block file exists in all three folders, and the file system is `HEALTHY` with an average replication of 3.0.

![fsck after setting replication to 3: every block has three live copies](figures/hadoop/12_replication_3_real_copies.png)

**The fault test.** Two of the three DataNodes are shut down, then the whole file is read from the one that is left: 557,316 lines (557,315 trips plus the header). When the two nodes are started again the file system is `HEALTHY` with average replication 3.0 and no under-replicated blocks.

| Two DataNodes stopped, file still readable | All three back, HEALTHY |
|---|---|
| ![Two DataNodes down, the file is still read in full](figures/hadoop/13_fault_test_two_datanodes_down.png) | ![All DataNodes back: HEALTHY, replication 3.0](figures/hadoop/14_all_datanodes_back.png) |

**Configuration** (the files are in [`hadoop/config`](hadoop/config)):

| File | What it sets |
|---|---|
| `core-site.xml` | `fs.defaultFS = hdfs://localhost:9000`, temporary folder |
| `hdfs-site-dn1_main.xml` | Use as `hdfs-site.xml`: replication 1, NameNode folder, DataNode 1 folder |
| `hdfs-site-dn2.xml`, `hdfs-site-dn3.xml` | Own data folder and own three ports for the extra DataNodes |

The default replication stays 1 in the files and is raised to 3 per file with `-setrep`, so the effect of the command is visible.

## Part 2: Spark Core

The notebook is one file, [`notebook/Divvy_Project.ipynb`](notebook/Divvy_Project.ipynb), because every step uses the Spark session and DataFrames of the steps before it. Steps 1 to 12 are Spark Core, 13 to 18 Spark ML, 19 to 22 the graph.

**Spark session** (Step 1):

| Setting | Value | Why |
|---|---|---|
| master | `local[6]` | 6 of the 8 threads of the laptop |
| `spark.driver.memory` | 4 GB | about 4.5 GB were free |
| `spark.sql.shuffle.partitions` | 24 | the default 200 is far too many for 557K rows |
| `spark.driver.extraJavaOptions` | `-Duser.language=en -Duser.country=US` | on an Arabic-locale Windows the Parquet file names got Arabic digits |
| `spark.hadoop.dfs.replication` | 3 | the cluster has 3 DataNodes, so Spark writes 3 copies like the main file |
| `spark.jars.packages` | `graphframes-spark4_2.13:0.10.0` | GraphFrames for Part 4 |

Versions: PySpark 4.0.3 on Java 17 (Hadoop itself runs on Java 8), Python 3.12, GraphFrames jar 0.10.0.

| Step | Result |
|---|---|
| Load from HDFS | 557,315 rows, 12 columns, 6 partitions (Spark cuts the 3 blocks into smaller splits so that 6 cores can work), about 5 s |
| Quality | 0 duplicate `trip_id`; `gender` empty 18.6%, `birthyear` 18.05%; 240,553 durations with a comma |
| Clean | Removed 267 trips shorter than 1 minute or longer than 24 hours, 557,048 kept (99.95%). Age = 2019 minus birth year, kept only between 10 and 90 |
| Join stations | 524,180 of 557,048 trips (94.1%) have both stations in the coordinate list |
| Rider type | Customer (casual) 31.5%, about 40.6 min per trip; Subscriber (member) 68.5%, about 14.3 min |
| Busiest station | Streeter Dr & Grand Ave (Navy Pier), 14,594 departures |
| Busiest route | Lake Shore Dr & Monroe St to Streeter Dr & Grand Ave, 1,880 trips |
| Statistics | mean trip 22.62 min, longest 1,430.97 min, mean 2.30 km, mean age 34.0, 5,642 bikes, 608 start stations; the RDD API gives the same numbers |
| Parquet to HDFS | `/divvy/clean/trips_2019_07`, four files of about 7.4 MB, read back 557,048 rows |

![Trips by hour, by day of the week and by duration, split by rider type](figures/spark/eda_hour_day_duration.png)

Members show two commuter peaks on weekdays (8 am and 5 pm) and take short trips. Casual riders ride mostly in the afternoon, 38% of their trips fall on a weekend (against 19% for members), and they keep the bike almost three times as long.

![Share of rider types and the age of riders](figures/spark/eda_usertype_age.png)

## Part 3: Spark ML

**Question:** is a trip made by a casual rider (`Customer`) or a member (`Subscriber`)? I used logistic regression because it is fast and every coefficient can be read.

**Features:** trip duration, hour, day of week, weekend flag, age (plus an "age missing" flag), gender, round-trip flag, distance in km (haversine from the station coordinates) and start station.

**Pipeline:** `StringIndexer` → `OneHotEncoder` → `VectorAssembler` → `StandardScaler` → `LogisticRegression` (`maxIter=50`, `regParam=0.001`). Random 80/20 split with seed 42: 445,314 training and 111,734 test rows.

| Metric | Value |
|---|---|
| AUC (ROC) | **0.928** (PR AUC 0.894) |
| Accuracy | **0.891** (the baseline "always say Subscriber" gives 0.683) |
| Precision / recall (casual) | 0.931 / 0.708 |
| F1 (weighted) | 0.886 |
| Confusion matrix | true Subscriber 74,506 · false Customer 1,860 · missed Customer 10,332 · true Customer 25,036 |

The model is careful rather than generous: when it says "casual" it is right 93% of the time, but it finds only 71% of the casual riders.

![ROC curve and confusion matrix](figures/ml/ml_roc_confusion.png)

**What the coefficients say.** Long trips, weekends, round trips and an unknown gender push towards "casual"; short weekday rush-hour trips push towards "member". The start stations that push hardest towards casual riders are Streeter Dr & Grand Ave, Lake Shore Dr & Monroe St, Shedd Aquarium, Michigan Ave & Oak St and Adler Planetarium: the tourist places. An unknown gender is itself a signal (96.7% of the riders with unknown gender are casual).

![Coefficients of the logistic regression](figures/ml/ml_coefficients.png)

**Scaling.** The model was trained on 10%, 25%, 50% and 100% of the training data:

| Share of training data | Rows | Time | Test AUC |
|---|---|---|---|
| 10% | 44,331 | 21.8 s | 0.921 |
| 25% | 111,636 | 22.7 s | 0.926 |
| 50% | 222,763 | 20.6 s | 0.927 |
| 100% | 445,314 | 26.0 s | 0.928 |

Ten times more data costs about 20% more time, so on this machine the time is dominated by Spark's fixed overhead (planning, one-hot encoding of 600 stations), not by the rows. This is a statement about one laptop in local mode, not a cluster benchmark.

![Training time against rows](figures/ml/ml_scaling.png)

**Random search (an extra; the course did not ask for tuning).** Twenty random combinations of `regParam` ∈ {0.0001, 0.001, 0.01, 0.1}, `elasticNetParam` ∈ {0, 0.5, 1} and `maxIter` ∈ {30, 50, 80}, each fitted on 80% of the training data and scored (AUC) on the other 20%. It took 10.6 minutes.

| Best five trials | regParam | elasticNet | maxIter | validation AUC |
|---|---|---|---|---|
| 12 | 0.001 | 1.0 | 50 | **0.9293** |
| 7 | 0.001 | 1.0 | 80 | 0.9293 |
| 16 | 0.001 | 0.5 | 50 | 0.9290 |
| 13 | 0.0001 | 1.0 | 30 | 0.9286 |
| 19 | 0.0001 | 1.0 | 50 | 0.9286 |

A strong regularisation is clearly bad (`regParam = 0.1` gives 0.78 to 0.89). The best trial, refitted on the whole training set, scores **0.9283 on the test set against 0.9275 for the first model: a gain of 0.0008.** Tuning barely matters here because the first guess was already close to the best; the useful lesson is that the model is robust, not that tuning failed. Both pipelines are saved in [`models/`](models) (`lr_usertype` and `lr_usertype_tuned`) and load with `PipelineModel.load(...)`.

## Part 4: Graph analytics

**The graph.** Nodes are stations (all 610 that appear in a trip, 571 of them with coordinates). Edges are routes: one directed edge from the start station to the end station, with the number of trips on it. Trips that start and end at the same station are not edges (they are counted as round trips). Result: **610 nodes, 69,816 routes carrying 526,206 trips**, and a check that no edge points at a missing node.

I used **GraphFrames**, the DataFrame version of GraphX, because GraphX is Scala-only and GraphFrames runs the same algorithms from Python.

### PageRank, computed two ways

PageRank scores a station by how much traffic *arrives* from other well-connected stations, not by how many trips start there. It was run with `resetProbability = 0.15` (the usual damping factor 0.85) for 15 iterations, in two ways that answer slightly different questions:

| | PageRank on **routes** | PageRank on **trips** |
|---|---|---|
| Graph | one edge per distinct pair of stations (69,816 edges) | one edge per trip (526,206 edges, a multigraph) |
| Meaning | how well connected the station is: how many different stations send riders to it | how much riding flows into it: busy routes count more than quiet ones |
| Question it answers | "Where do many different places lead?" | "Where does the traffic end up?" |

In both cases the scores add up to 610, the number of stations. Top ten by each method (rank by plain departures for comparison):

| Station | PageRank on trips | rank | PageRank on routes | rank | rank by departures |
|---|---|---|---|---|---|
| Streeter Dr & Grand Ave (Navy Pier) | 11.34 | 1 | 2.87 | 2 | 1 |
| Lake Shore Dr & North Blvd | 8.89 | 2 | 2.61 | 3 | 3 |
| Lake Shore Dr & Monroe St | 6.57 | 3 | 2.97 | 1 | 2 |
| Theater on the Lake | 6.29 | 4 | 2.35 | 5 | 5 |
| Michigan Ave & Oak St | 5.36 | 5 | 2.37 | 4 | 4 |
| Michigan Ave & Washington St | 4.87 | 6 | 2.21 | 8 | 6 |
| Millennium Park | 4.56 | 7 | 2.31 | 6 | 9 |
| Clinton St & Washington Blvd | 4.32 | 8 | 1.87 | 18 | 10 |
| Clinton St & Madison St | 4.17 | 9 | 2.02 | 11 | 8 |
| Canal St & Adams St | 3.99 | 10 | 1.72 | 47 | 7 |

The two methods pick the same five lakefront stations, in a different order: Lake Shore Dr & Monroe St leads on routes, Streeter Dr & Grand Ave on trips. The gaps below the top are the interesting part:

- **Canal St & Adams St** (the Union Station area) is 7th by departures and 10th on trips, but only **47th on routes**. A huge amount of traffic, but from a small set of stations: a commuter funnel, not a crossroads.
- **Kedzie Ave & Milwaukee Ave** is **19th on routes** but 151st by departures (1,278 trips). It is a small station that many different stations feed: a connector that a trip count alone would miss.
- Overall PageRank follows trip counts closely (Spearman correlation with departures 0.93 on trips, 0.96 on routes), so it adds the most at the edges of the ranking.

Spark's route PageRank was cross-checked with NetworkX on the same edge list: the same five stations lead in the same order, with scores 2.97, 2.86, 2.60, 2.37 and 2.35.

![PageRank on the map and the top 15 stations; orange bars are stations used mostly by casual riders](figures/graph/graph_map_pagerank.png)

![PageRank against departures: most stations follow the trend, a few are well connected without being busy](figures/graph/graph_pagerank_vs_count.png)

### Connected components and communities

- **Connected components: 2.** One component holds 609 stations; the other is a single station (Calumet Ave & 71st St, with 2 departures, both round trips). The network is effectively one piece.
- **Label propagation** on the routes with at least 15 trips (10 iterations) finds **168 groups, 6 of them with five or more stations**:

| Stations | Where |
|---|---|
| 305 | Downtown and most of the west and south side. The biggest group; I do not claim it is one neighbourhood |
| 74 | North side lakefront: Lakeview and Uptown |
| 18 | Hyde Park, around the University of Chicago |
| 15 | Far north side, from Lincoln Square to Loyola |
| 13 | Evanston, around Northwestern University |
| 11 | Rogers Park |

The other 162 groups have one to four stations (174 stations in all) and are drawn in grey. The groups come from trips alone, with no map information, and still end up as real neighbourhoods, which is what makes the first map convincing.

![The graph drawn without a map and then on the real map of Chicago](figures/analysis/01_Before_After_Chicago.png)

The same stations on Chicago's community areas (grouped into 22 districts):

![Stations on a map of Chicago's districts](figures/maps/Chicago_Divvy_Map_Districts.png)

## Extra analysis: what the data says about the city

Beyond the course requirements I joined the trips with a daily weather archive ([Open-Meteo](https://open-meteo.com)) and public event dates. The full write-up, with sources, is in [`analysis/FINDINGS.md`](analysis/FINDINGS.md). The highlights:

**Every place is used for something different.** On July 4 (a Thursday holiday) downtown offices and train stations lose 83% of their trips, Hyde Park does not change at all (333 against 333), the north side lakefront gains 33%, Navy Pier 87% and the Museum Campus 106%.

![The holiday test](figures/analysis/04_Holiday_Test.png)

**Tourists and commuters live in different places.** The stations with the highest share of casual riders are the Field Museum (82%), Shedd Aquarium (80%), Navy Pier (80%) and Lake Shore Dr & Monroe St (78%). A tourist trip at Navy Pier takes a median of 28 minutes; a commuter trip at the offices, 11.

![Who rides where](figures/analysis/02_Tourists_vs_Commuters_Map.png)

**You can see the commuter trains in bike data.** On weekday mornings 1,131 more bikes leave the Union Station area than arrive, and they pile up at the offices (Franklin St & Monroe St +1,774). In the evening it reverses.

![Morning and evening tide](figures/analysis/03_Commuter_Tide_Map.png)

**Rain matters, heat does not.** The correlation of daily trips with rain is −0.59, with temperature −0.05. A day with 5 mm of rain or more loses about 3,360 trips (−18%). Two facts (weekend or not, rain or not) explain 34% of the daily changes; the day of the week alone explains 3%.

![July day by day, with rain, heat and events](figures/analysis/05_July_Calendar.png)

**Events show up too.** Pitchfork Music Festival nearly doubled the trips to Union Park (1.9 times), the Navy Pier fireworks are visible every Wednesday and Saturday at 10 pm, and Saturday July 20 (93 °F, excessive heat warning) had 22% fewer trips than the other Saturdays.

**The University of Chicago question.** In July (summer) Hyde Park is 1.6% of all trips; in October it is 3.2%. While the whole city fell by a third, Hyde Park grew by 31%. That fits students returning, but it is a link in the data, not a proof: October is also a different season.

![Hyde Park in July and October](figures/analysis/06_HydePark_July_vs_October.png)

A short animation of a whole day on the map is in [`figures/analysis/07_A_Day_in_Chicago.gif`](figures/analysis/07_A_Day_in_Chicago.gif).

## Run it yourself

**You need:** Windows 11 (the commands are for Command Prompt; on Linux or macOS the HDFS and Spark parts are the same with other paths), Java 8 for Hadoop, Java 17 for Spark, Python 3.12, Hadoop 3.3.0 (with `winutils.exe` and `hadoop.dll` on Windows) and about 5 GB of free memory.

```bash
pip install pyspark==4.0.3 notebook pandas matplotlib numpy scipy networkx requests pillow
```

1. **Data:** `python data/get_data.py` (see [The data](#the-data)).
2. **Hadoop:** install the config files and start HDFS, then upload the two CSV files into `/divvy/raw` with 32 MB blocks, as in [`hadoop/COMMANDS.md`](hadoop/COMMANDS.md) (steps 2 to 4). Add the extra DataNodes (steps 6 and 7) if you want to repeat Part 1.
3. **Notebook:** set `JAVA17_HOME` to a Java 17 folder (Spark 4 needs it; Hadoop keeps using Java 8), then start Jupyter from the repository root and run all cells. It takes about 25 minutes, most of it the random search, and needs the internet once for the GraphFrames jar.

   ```bat
   set JAVA17_HOME=C:\path\to\jdk-17
   python -m notebook --no-browser --port=8888 --notebook-dir=notebook
   ```

   Spark's web page is at <http://localhost:4040> while it runs. If your HDFS is not on `localhost:9000`, change `HDFS` in the first code cell.
4. **Maps and extra analysis (optional):** `python graph/export_graph_nodes.py` rebuilds `graph/graph_nodes.csv` with Spark; `python graph/make_chicago_map.py` and `python graph/make_chicago_district_map.py` draw the two maps (OpenStreetMap tiles are downloaded once into `graph/tiles`, politely, with a pause between requests); `python analysis/make_extras_charts.py`, `make_extras_maps.py` and `make_gif.py` draw the extra figures into `figures/analysis`. The October figures in `analysis/july_vs_october.csv` come from the Divvy Q4 2019 file and are stored as a table.

The Spark ML models are saved in `models/`, and Spark itself writes the cleaned data and the models to `/divvy/clean` and `/divvy/models` in HDFS.

## Limits

- **One laptop.** Spark runs in `local[6]` and the three DataNodes share one disk, so replication shows the mechanism but gives no real safety, and the scaling test shows training time on 10% to 100% of the data, not on more machines.
- **Missing demographics.** Gender (18.6%) and birth year (18%) are empty for many riders, mostly casual ones. The model uses an "age missing" flag and "unknown" gender, and unknown gender is itself a signal, so the model partly learns *who fills in the form*.
- **Coordinates.** The 2019 trip file has no coordinates; they come from the 2017 station list. 39 of the 610 stations are not in it, so they are in the graph but not on the maps, and 5.9% of trips lack a distance.
- **Small search.** The random search tried 20 combinations because of the hardware, and the gain was small.
- **One month.** July is summer: the commuter, tourist and weather findings describe July 2019, not the whole year.
- **Not proof.** The event explanations (festivals, fireworks, students) are consistent with the data and checked against public sources, but the data alone cannot prove the cause.

## Credits and licence

Trip data: Divvy, used under the [Divvy Data License Agreement](https://divvybikes.com/data-license-agreement); it is not redistributed here except a 1,000-row sample. Maps: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). District boundaries: City of Chicago Data Portal (community areas). Weather: Open-Meteo. Event dates: the sources listed in [`analysis/FINDINGS.md`](analysis/FINDINGS.md).

The code is released under the [MIT licence](LICENSE). Built by Abdullatif Al-Khanbashi.

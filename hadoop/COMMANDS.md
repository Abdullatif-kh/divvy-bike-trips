# Hadoop commands

Everything here was typed by hand in a normal Windows **Command Prompt** (no wrapper scripts), from a working folder with an English path (`C:\DivvyProject`), because Hadoop on Windows cannot read Arabic or relative paths. Replace `C:\DivvyProject` and `C:\hadoop-3.3.0` with your own folders. The same HDFS commands work unchanged on Linux and macOS; only the paths, `start-dfs`, `findstr` and `dir` differ.

Versions: Hadoop 3.3.0 on Java 8 (with `winutils.exe` and `hadoop.dll` for Windows), Windows 11, 16 GB RAM.

## 1. Get the data

```bat
python data\get_data.py
```

This downloads the two official zip files and writes `data\Divvy_Trips_2019_07.csv` (557,315 trips) and `data\Divvy_Stations.csv` (585 stations). See the [README](../README.md#the-data).

## 2. Check the installation

```bat
echo %JAVA_HOME%
"%JAVA_HOME%\bin\java" -version
hadoop version
type C:\hadoop-3.3.0\etc\hadoop\core-site.xml | findstr "<name> <value>"
type C:\hadoop-3.3.0\etc\hadoop\hdfs-site.xml | findstr "<name> <value>"
hdfs getconf -confKey dfs.blocksize
hdfs getconf -confKey dfs.replication
```

Copy `config/core-site.xml` and `config/hdfs-site-dn1_main.xml` (renamed to `hdfs-site.xml`) into `C:\hadoop-3.3.0\etc\hadoop`, then format the NameNode once: `hdfs namenode -format`. The defaults are a 128 MB block and replication 1.

## 3. Start HDFS

```bat
C:\hadoop-3.3.0\sbin\start-dfs.cmd
jps
hdfs dfsadmin -safemode wait
hdfs dfsadmin -report | findstr /i "Configured Remaining Live"
```

`jps` should list `NameNode` and `DataNode`. The report shows 1 live DataNode.

## 4. Upload the data with 32 MB blocks

```bat
hdfs dfs -mkdir -p /divvy/raw
hdfs dfs -D dfs.blocksize=33554432 -put C:/DivvyProject/data/Divvy_Trips_2019_07.csv /divvy/raw/
hdfs dfs -put C:/DivvyProject/data/Divvy_Stations.csv /divvy/raw/
hdfs dfs -ls -h /divvy/raw
hdfs dfs -head /divvy/raw/Divvy_Trips_2019_07.csv
```

With the default 128 MB block a 74.5 MB file is a single block and there is nothing to show about how HDFS splits data. With 32 MB blocks it becomes three (32 MB, 32 MB, 10.5 MB).

## 5. See how the data is spread

```bat
hdfs fsck /divvy/raw/Divvy_Trips_2019_07.csv -files -blocks -locations | findstr /i "len= Total.blocks Average Default HEALTHY"
```

Note the three block ids it prints (`blk_<id>`) and look for their files on disk:

```bat
dir /s /b C:\hadoop-3.3.0\data\datanode\current | findstr "blk_<id1> blk_<id2> blk_<id3>"
```

Each block is one file plus a `.meta` file (its checksum). The NameNode web page is at <http://localhost:9870>.

## 6. Add DataNode 2 and DataNode 3 on the same machine

Each extra DataNode is a copy of the Hadoop config folder with its own data folder and its own three ports. Nothing else changes, and no virtual machine is needed.

```bat
xcopy C:\hadoop-3.3.0\etc\hadoop C:\hadoop-3.3.0\etc\hadoop-dn2\ /E /I /Q /Y
xcopy C:\hadoop-3.3.0\etc\hadoop C:\hadoop-3.3.0\etc\hadoop-dn3\ /E /I /Q /Y
copy /Y hadoop\config\hdfs-site-dn2.xml C:\hadoop-3.3.0\etc\hadoop-dn2\hdfs-site.xml
copy /Y hadoop\config\hdfs-site-dn3.xml C:\hadoop-3.3.0\etc\hadoop-dn3\hdfs-site.xml
start "DataNode 2" hdfs --config C:\hadoop-3.3.0\etc\hadoop-dn2 datanode
start "DataNode 3" hdfs --config C:\hadoop-3.3.0\etc\hadoop-dn3 datanode
jps
hdfs dfsadmin -report | findstr /i "Live Name:"
```

| DataNode | data folder | data / web / ipc port |
|---|---|---|
| 1 | `C:/hadoop-3.3.0/data/datanode` | 9866 / 9864 / 9867 |
| 2 | `C:/hadoop-3.3.0/data/datanode2` | 9876 / 9874 / 9877 |
| 3 | `C:/hadoop-3.3.0/data/datanode3` | 9886 / 9884 / 9887 |

The NameNode listens on 9000 (web page 9870).

## 7. Replication factor 3

```bat
hdfs dfs -setrep -w 3 /divvy/raw/Divvy_Trips_2019_07.csv
hdfs fsck /divvy/raw/Divvy_Trips_2019_07.csv -files -blocks -locations | findstr /i "len= Average Under-replicated HEALTHY"
dir /s /b C:\hadoop-3.3.0\data\datanode C:\hadoop-3.3.0\data\datanode2 C:\hadoop-3.3.0\data\datanode3 | findstr /e "blk_<id1>"
```

Every block now reports `Live_repl=3` on ports 9866, 9876 and 9886, and the same block file exists in all three data folders.

## 8. Stop two DataNodes and still read the file

```bat
hdfs dfsadmin -shutdownDatanode 127.0.0.1:9867
hdfs dfsadmin -shutdownDatanode 127.0.0.1:9877
jps
hdfs dfs -cat /divvy/raw/Divvy_Trips_2019_07.csv 2>nul | find /c /v ""
```

The `-shutdownDatanode` command takes the **ipc** port. With only DataNode 3 alive, the whole file is still read: 557,316 lines (557,315 trips plus the header). `2>nul` hides the pages of Java warnings about the dead nodes so only the count is shown.

## 9. Start them again

```bat
start "DataNode 1" hdfs datanode
start "DataNode 2" hdfs --config C:\hadoop-3.3.0\etc\hadoop-dn2 datanode
jps
hdfs fsck /divvy/raw/Divvy_Trips_2019_07.csv | findstr /i "Average Under-replicated HEALTHY"
```

HEALTHY, average replication 3.0, 0 under-replicated blocks.

## Stop HDFS at the end

```bat
hdfs dfsadmin -shutdownDatanode 127.0.0.1:9867
hdfs dfsadmin -shutdownDatanode 127.0.0.1:9877
hdfs dfsadmin -shutdownDatanode 127.0.0.1:9887
C:\hadoop-3.3.0\sbin\stop-dfs.cmd
```

## Checks after the Spark run

```bat
hdfs dfs -ls -h /divvy/clean/trips_2019_07
hdfs dfs -du -s -h /divvy/raw /divvy/clean /divvy/models
hdfs fsck /divvy | findstr /i "Total Under-replicated Average Status"
```

To copy the saved Spark ML models out of HDFS (they are already in [`models/`](../models)):

```bat
hdfs dfs -get /divvy/models/lr_usertype models/
hdfs dfs -get /divvy/models/lr_usertype_tuned models/
```

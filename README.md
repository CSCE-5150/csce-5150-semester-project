<a id="readme-top"></a>

# Pathfinding Algorithm Analysis

CSCE 5150 semester project comparing shortest-path algorithms on directed
road-network graphs. The Python implementation includes Dijkstra, A*, and
Bellman-Ford, a shared result model, reproducible New York datasets, Jupyter
experiment notebooks, and tests for correctness and performance-related
measurements.

## What the project does

- Finds routes on directed graphs, including multigraphs with parallel roads.
- Compares route distance and estimated travel time using configurable edge
  weights.
- Reports the selected path, total cost, elapsed time, and number of explored
  nodes.
- Checks route costs against known results and NetworkX reference algorithms.
- Demonstrates timestamped traffic observations, fallback speeds, and road
  closures without modifying the input graph.

## Algorithms

| Algorithm | Implementation | Weight requirements | Summary |
| --- | --- | --- | --- |
| Dijkstra | `Dijkstra` | Finite, nonnegative weights | Uses a priority queue and stops when the destination is settled. |
| A* | `AStar` | Finite, nonnegative weights | Uses Haversine distance as a heuristic for `length`; uses a zero heuristic for other weight types. |
| Bellman-Ford | `BellmanFord` | Finite weights; detects reachable negative cycles | Relaxes directed edges and supports negative-weight cases used in tests. |

All three algorithms return a `PathResult` with the algorithm name, endpoints,
path, total cost, elapsed milliseconds, explored-node count, and whether a path
was found. Unreachable destinations return an empty path and infinite cost;
missing nodes and invalid weights raise errors.

## Datasets and notebooks

The datasets are pinned extracts from
[HBNU-NLP/InstructOSM](https://huggingface.co/datasets/HBNU-NLP/InstructOSM)
and are included in the repository. Dataset manifests record provenance,
checksums, graph statistics, and licensing.

### Canal Street team extract

`data/canal_street/` contains a small, directed New York graph with 23 nodes and
39 road edges, plus CSV node, edge, and route-query files and an offline map.
The three agreed source-destination queries support the shared notebook
experiment. The notebook verifies dataset checksums before loading the graph.

Open [`notebooks/pathfinding_test_harness.ipynb`](notebooks/pathfinding_test_harness.ipynb)
and run its cells in order. Select the project's Python environment as the
kernel, set `ENVIRONMENT = "local"`, and choose `QUERY_ID` 1, 2, or 3 for the
route visualization. The final section runs the query set repeatedly and
reports route cost, runtime, traced Python memory, explored nodes, and
correctness.

### Expanded New York graph

`data/new_york_medium/` contains a pinned medium-scale directed road graph
(14,847 nodes and 34,248 edges) and route queries. Its manifest also records
the largest strongly connected component size. This dataset supports a
separate, broader experiment; it does not replace the Canal Street extract.

Open [`notebooks/new_york_medium_pathfinding_harness.ipynb`](notebooks/new_york_medium_pathfinding_harness.ipynb)
for the expanded graph experiment. The graph and dataset integrity checks can
also be run with:

```sh
poetry run pytest tests/test_new_york_dataset.py -q
```

### Dataset limitations and attribution

The bundled graphs are fixed OSM-derived road-network snapshots. They are not
live traffic feeds, and route optimality applies only within the supplied graph
coverage. Traffic-weighting behavior is exercised with timestamped
`TrafficObservation` inputs; the bundled GraphML's static speed or travel-time
attributes are not timestamped NYC DOT observations.

Data source: InstructOSM / HBNU-NLP, © OpenStreetMap contributors. The source
data is licensed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
See the dataset manifests in `data/canal_street/` and `data/new_york_medium/`
for file-level provenance and checksums.

## Setup

Requirements: Python 3.12 and Poetry. Dependencies are declared in
`pyproject.toml` and pinned in `poetry.lock`.

```sh
git clone https://github.com/CSCE-5150/csce-5150-semester-project.git
cd csce-5150-semester-project
poetry install
```

Run the test suite from the repository root:

```sh
poetry run pytest -q
```

Run the Canal Street or expanded New York notebook with Jupyter:

```sh
poetry run jupyter notebook --notebook-dir=notebooks
```

## Compare distance and travel-time routes

The command-line example compares a shortest-distance route with a
fastest-estimated-time route on the bundled expanded New York graph:

```sh
poetry run python -m scripts.run_traffic_route --query 3
```

Use `--query`, `--graph`, and `--queries` to select the route or input files.
The script uses `speed_kmh` or `travel_time_min` attributes in the static
GraphML file and applies `--default-speed-kph` (30 by default) where neither
attribute is available. It prints each route, its distance, estimated travel
time, and whether the two paths match.

The reusable traffic-weighting API is in
`pathfinder/model/traffic_weights.py`. `apply_traffic_weights` takes a graph,
timestamp, observations, and a default speed in km/h; it returns a weighted
graph copy with `travel_time_s` edge weights. The latest applicable
observation is used, stale or absent observations fall back to the default
speed, and closures remove affected edges from the copy. Supply the returned
graph to a pathfinder with `weight="travel_time_s"`.

## Run with Docker (optional)

Docker Compose starts Jupyter on port 8888 and mounts the project into the
container:

```sh
docker compose up --build
```

Open [http://localhost:8888](http://localhost:8888) and select a notebook.
Stop the container with `Ctrl+C`, or run `docker compose down` in another
terminal.

## Project layout

```text
pathfinder/
  data_model/       Shared path result
  dao/              NetworkX graph loading
  model/            Dijkstra, A*, Bellman-Ford, traffic weights
data/               Bundled GraphML, CSVs, maps, and manifests
notebooks/          Canal Street and expanded New York experiment harnesses
scripts/            Command-line route comparison
tests/              Algorithm, traffic-weight, and dataset tests
```

## Performance and interpretation

The expected asymptotic bounds for binary-heap Dijkstra and consistent-heuristic
A* are `O((V + E) log V)` time and `O(V)` auxiliary search space. Bellman-Ford
uses `O(VE)` time and `O(V)` auxiliary space. These bounds describe the
algorithms, not measured outcomes for every graph or input.

Notebook timing and memory values are experimental measurements. In
particular, Python memory tracing adds overhead and does not include every
native allocation. The small Canal Street graph is useful for shared
correctness demonstrations, not for drawing conclusions about large-graph
scaling. The expanded graph provides a broader New York test, but neither
dataset covers the full city.

## Design diagrams

![Class diagram](images/class_digram.svg)

![Sequence diagram](images/sequence_digram.svg)

## Team

- Dinh Cao Dat Nguyen
- Larry Johnson
- Latha Saladi, Madhavi
- Shreya Shah

[Back to top](#readme-top)

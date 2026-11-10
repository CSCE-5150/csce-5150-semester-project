<!-- ABOUT THE PROJECT -->

<a id="readme-top"></a>

## About The Project

# Pathfinding Algorithm Analysis

The objective is to understand how graph size, structure, and edge weights affect algorithmic efficiency, correctness, and practical route selection. Applications include road navigation, delivery logistics, communication networks, and emergency response.

## Project Goals

1. **Implement shortest-path algorithms** – Design, implement, and explain Dijkstra, A*, and Bellman-Ford.
2. **Compare equivalent routing queries** – Evaluate each algorithm using the same reachable source–destination pairs on each graph.
3. **Analyze complexity** – Compare theoretical time and auxiliary-space complexity with observed behavior.
4. **Benchmark performance** – Measure execution time, peak memory, explored vertices, path cost, and path optimality.
5. **Visualize routes** – Display selected paths on road-network maps and interpret performance trade-offs.

### Built With

The presentation specifies GraphML road data and NetworkX for graph loading and validation. Python-based implementations and visualization are planned; the precise development environment and dependencies have not yet been finalized.

* [![Python][Python.org]][Python-url]
* [![Jupyter][Jupyter.org]][Jupyter-url]
* [![Docker][Docker.com]][Docker-url]
* [![NetworkX][NetworkX.org]][NetworkX-url]
* [![OpenStreetMap][OSM.org]][OSM-url]

### Prerequisites

Below is the list of software required to develop and run the application.

1. Git

   ```sh
   brew install git
   ```

2. Docker Desktop

   Install Docker Desktop for macOS:

   [https://www.docker.com/products/docker-desktop/](https://www.docker.com/products/docker-desktop/)

   Verify Docker is installed:

   ```sh
   docker --version
   docker compose version
   ```


### Installation

Below are the steps for installing and setting up the application.

1. Clone the repository

   ```sh
   git clone https://github.com/johnsonlarryl/csce-5150-semester-project
   ```

2. Change into the project directory

   ```sh
   cd csce-5150-semester-project
   ```

3. Build the Docker images

   ```sh
   docker compose build
   ```

4. Start the application

   ```sh
   docker compose up -d
   ```

5. Verify the containers are running

   ```sh
   docker compose ps
   ```

6. View application logs

   ```sh
   docker compose logs -f
   ```
   
### Usage

#### Jupyter Notebooks 

Access notebooks locally at http://localhost:8888

#### Running automated test cases

```sh
docker compose exec csce-5150-semester-project bash

poetry run pytest
```
 
## Design

#### Class Diagram
<img src="images/class_digram.svg" alt="Class Diagram" width="700" height="600">
<br>
<br>

#### Sequence Diagram
<img src="images/sequence_digram.svg" alt="Sequence Diagram" width="700" height="600">

## Dataset: InstructOSM

The proposed dataset is [HBNU-NLP/InstructOSM](https://huggingface.co/datasets/HBNU-NLP/InstructOSM), an OpenStreetMap-derived collection of road networks in **GraphML** format. The presentation identifies **12 graphs** across four cities and three graph scales.

| City | Small (nodes / edges) | Medium (nodes / edges) | Large (nodes / edges) |
| --- | ---: | ---: | ---: |
| Seoul | 1,928 / 4,700 | 15,188 / 39,856 | 50,475 / 137,865 |
| London | 2,451 / 5,054 | 14,595 / 33,012 | 50,301 / 117,618 |
| New York | 1,755 / 3,577 | 14,847 / 34,248 | 50,306 / 122,668 |
| Tokyo | 1,612 / 4,091 | 15,155 / 39,289 | 50,231 / 131,806 |

Graph nodes represent intersections or locations; edges represent road connections. Planned attributes to inspect include node IDs, geographic coordinates (`x`, `y`), edge endpoints (`u`, `v`), road length (`length`), and optional road direction/type (`oneway`, `highway`). **Exact GraphML attribute names and graph statistics will be verified after downloading and loading the files.** Road length in meters will be used as the edge weight when available, preserving one-way restrictions.

## Algorithms

### Dijkstra's Algorithm

Finds the minimum-cost path on graphs with **nonnegative edge weights**. Uses a min-priority queue, distance table, and parent map. Dijkstra provides a weighted shortest-path baseline for the road-network experiments.

- **Time:** `O((n + m) log n)`
- **Auxiliary space:** `O(n)`
- **Limitation:** Cannot generally handle negative edge weights.

### A* Search

Uses `f(v) = g(v) + h(v)` to combine the cost from the source with an estimate of the remaining cost to the destination. The planned heuristic is a **verified geographic lower bound in meters**; if suitable coordinates or a valid bound are unavailable, use `h(v) = 0`.

- **Time:** `O((n + m) log n)` under the presentation's consistent-heuristic and indexed-heap assumptions.
- **Auxiliary space:** `O(n)` under those assumptions.
- **Optimality:** A consistent heuristic preserves optimal shortest paths. An admissible but inconsistent heuristic requires reopening vertices and may lead to repeated expansions.
- **Goal:** Evaluate whether goal-directed search reduces explored vertices relative to Dijkstra.

### Bellman-Ford Algorithm

#### Run the road-graph implementation

`BellmanFord(graph).find_shortest_path(source, destination)` is implemented in
`pathfinder/model/shortest_path.py` and returns the shared `PathResult`.
The current implementation accepts finite, nonnegative `length` values in meters,
preserves directed roads, and considers parallel road edges. Missing or invalid
lengths raise `ValueError`; missing endpoints raise `networkx.NodeNotFound`.
An unreachable destination returns an empty path, infinite distance, and
`path_found=False`. The graph is not modified.

The notebook `notebooks/pathfinding_test_harness.ipynb` now uses the **fixed Canal
Street team extract** in `data/canal_street`: 23 nodes and 39 directed roads. The
original packaged GraphML, CSV files, offline map, attribution, and pinned manifest
are retained unchanged. File checksums are verified before the notebook loads the
graph through `NetworkXGraphDAO(graph=...)`. No dataset download or random route
selection is needed for the team experiment.

Select the project's Python environment as the notebook kernel and run the cells
in order with `ENVIRONMENT = "local"`. Set `QUERY_ID` to 1, 2, or 3 to change the
main route plot. The final section runs all three pairs from `queries.csv` five
times and displays paths, distances, median runtime, peak traced Python allocations,
explored nodes, and correctness. Loading is outside the measured search; timing
includes memory tracing overhead. Saved outputs are cleared to avoid stale results.

| Team query | Source | Destination | Reference distance (m) |
| --- | --- | --- | ---: |
| 1 | 5706569898 | 42445489 | 518.522233 |
| 2 | 42445489 | 5706569898 | 218.070110 |
| 3 | 42428428 | 42445489 | 722.143711 |

Road directions and `length` in meters are preserved. GraphML node IDs are loaded
as integers and CSV query IDs are converted to match. The graph's known
longitude/latitude coordinates use EPSG:4326 for plotting. These distances are
optimal **inside the extract**, not necessarily in the full city network. This
small fixed dataset supports a shared correctness demonstration; larger datasets
would still be needed for claims about scaling.

Dataset source: InstructOSM / HBNU-NLP, © OpenStreetMap contributors, ODbL 1.0.
See `data/canal_street/manifest.json` and the supplied dataset README for provenance.

### Separate expanded New York experiment

The expanded, bounded New York road graph is a separate dataset for broader
route experiments and future NYC DOT integration. It does not replace or alter
the Canal Street dataset, its tests, or its notebook. Its graph and route inputs
are stored under `data/new_york_medium/`, with provenance and checksums in that
directory's manifest.

Use the separate notebook
[`notebooks/new_york_medium_pathfinding_harness.ipynb`](notebooks/new_york_medium_pathfinding_harness.ipynb)
and test file `tests/test_new_york_dataset.py` for this graph. The notebook
defaults to query 3, a 1.20-mile route across Walker Street, Centre Street,
Cleveland Place, Lafayette Street, Astor Place, and 4th Avenue. It plots the
route on the road-network graph without a real-world map background.

Run its offline dataset checks with:

```sh
poetry run pytest tests/test_new_york_dataset.py -q
```

`nodes_explored` counts distinct reachable vertices processed during relaxation
(including sinks), rather than counting the same vertex again on every pass.
Execution time includes input validation, distance initialization, relaxation,
and route reconstruction. Peak traced Python memory is measured by the notebook,
not stored in `PathResult`, and does not include all native allocations.

Run the offline correctness tests from the project root:

```sh
poetry run pytest -q
```

The dataset files are committed separately by the dataset teammate. Place the
package's files under `data/canal_street` before running the notebook. Until that
folder is present, dataset-specific tests skip and algorithm unit tests still run.

The Canal Street checks run offline with the normal test suite. An additional,
optional integration test for the larger original graph downloads/caches one public GraphML file:

```sh
PATHFINDER_GRAPHML_FILENAME=maps/new_york/small/graph.graphml poetry run pytest tests/test_bellman_ford.py::test_instructosm_road_graph -q
```

With a local virtual environment, replace `poetry run` with `.venv/bin/python -m`.

#### Algorithm background

Computes shortest-path distances from a source through repeated edge relaxation, for up to `n - 1` passes, with early termination when a pass produces no updates. An additional pass can detect a negative-weight cycle reachable from the source.

- **Time:** `O(nm)`
- **Auxiliary space:** `O(n)`
- **Advantage:** Supports negative edge weights and detects reachable negative-weight cycles.
- **Experiment note:** Real road lengths remain nonnegative; negative-weight cases will be tested separately using synthetic directed graphs.

### Time-indexed traffic weights

`pathfinder/model/traffic_weights.py` provides `TrafficObservation` and
`apply_traffic_weights`. The function takes a graph, a target timestamp, a
default speed in km/h, and timestamped speed, travel-time, or closure
observations. It returns a weighted copy with `travel_time_s` values; the
source graph remains unchanged. For each road it uses the latest observation
at or before the requested time, falling back to the supplied default speed
when no recent observation matches. Closed roads are removed from the copy so
routes are recalculated around them.

Pass that copy to `Dijkstra(graph, weight="travel_time_s")`,
`AStar(graph, weight="travel_time_s")`, or
`BellmanFord(graph, weight="travel_time_s")`. A* uses a zero heuristic for
non-distance weights, preserving optimality. Existing callers continue to use
`length` in meters. The observation model is independent of the upstream NYC
DOT file schema; a small adapter will be needed when issue #13's data pipeline
is ready. This currently computes a fixed-time snapshot and reruns the route
search when the requested time changes.

To compare a shortest-distance route with a fastest-time route on the bundled
New York graph, run this from the project root:

```sh
python -m scripts.run_traffic_route --query 3
```

The script reads the graph's stored `speed_kmh` (or `travel_time_min`) values
and prints both routes, their distance and estimated travel time, and whether
the paths differ. These are static OSM-derived speed attributes, not
timestamped NYC DOT observations.

Here, `n` is the number of vertices and `m` is the number of edges. Auxiliary-space bounds exclude graph storage.

## Algorithm Comparison

| Characteristic | Dijkstra | A* | Bellman-Ford |
| --- | --- | --- | --- |
| Main structure | Min-heap | Min-heap + heuristic | Repeated edge passes |
| Time complexity | `O((n + m) log n)` | `O((n + m) log n)`* | `O(nm)` |
| Auxiliary space | `O(n)` | `O(n)`* | `O(n)` |
| Supported edge weights | Nonnegative | Nonnegative | May be negative |
| Optimality conditions | Nonnegative weights | Consistent heuristic* | No reachable negative-weight cycle affecting the result |

A* bounds assume a consistent heuristic and indexed heap on a finite graph, as specified in the presentation.

## Experimental Workflow

The planned workflow is **generate/load → execute → measure/analyze → compare**, with iterative adjustments to experimental settings as needed.

1. **Load and prepare graphs:** Download selected InstructOSM GraphML files, inspect their attributes, load them into NetworkX, and build adjacency lists. Measure graph-loading time separately.
2. **Select queries:** Use the same reachable source–destination pairs across algorithms for each graph.
3. **Execute algorithms:** Run Dijkstra, A*, and Bellman-Ford with consistent graph inputs and edge-weight definitions. Record algorithm-specific work such as A* expansions and Bellman-Ford passes/relaxations.
4. **Measure performance:** Repeat trials and collect runtime, peak memory, distinct explored vertices, and path cost.
5. **Validate correctness:** Check returned paths and costs against NetworkX shortest-path results under the applicable algorithm assumptions.
6. **Compare graph scales:** Evaluate small, medium, and large road graphs. Conduct negative-weight Bellman-Ford tests separately on synthetic graphs.
7. **Visualize findings:** Plot performance against graph size and visualize selected routes on city maps.

**Comparison caveat:** Bellman-Ford computes source-to-all-vertices distances, while the A* experiment targets a single destination. Results will disclose this difference in work scope.

## Evaluation Metrics

| Metric | What It Measures | Planned Evaluation |
| --- | --- | --- |
| Execution Time | Time required to compute a path | Elapsed time in milliseconds |
| Memory Utilization | Memory consumed during execution | Peak memory in MB |
| Nodes Explored | Vertices processed during search | Count distinct expanded/processed vertices |
| Path Cost | Total weight of returned path | Sum edge weights, in meters for road graphs |
| Path Optimality | Whether the returned path is shortest | Compare against a verified optimal solution |

The project combines **experimental benchmarking** with **Big-O complexity analysis** to explain observed scaling and correctness.

## Research Hypotheses

- **Dijkstra, A*, and Bellman-Ford** should return the same optimal path cost on valid nonnegative road-network queries, although equal-cost routes may differ.
- **A*** is expected to explore fewer nodes than Dijkstra when a useful, valid heuristic is available; peak memory will also be measured.
- **Bellman-Ford** is expected to scale least favorably as graph sizes increase from approximately 2,000 to 50,000 vertices.

These are **hypotheses**, not measured results.

## Contact

[Dinh Cao Dat Nguyen](mailto:DatNguyen2@my.unt.edu)
[Larry Johnson](mailto:johnson.larry.l@gmail.com)
[Latha Saladi, Madhavi](MadhaviLathaSaladi@my.unt.edu)
[Shreya Shah](mailto:ShreyaShah2@my.unt.edu)


<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- MARKDOWN LINKS & IMAGES -->

[Python-url]: https://python.org
[Python.org]: https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white
[Jupyter-url]: https://jupyter.org
[Jupyter.org]: https://img.shields.io/badge/Jupyter-F37626.svg?&style=for-the-badge&logo=Jupyter&logoColor=white
[Docker-url]: https://www.docker.com/
[Docker.com]: https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white
[NetworkX-url]: https://networkx.org/
[NetworkX.org]: https://img.shields.io/badge/NetworkX-2C5BB4?style=for-the-badge
[OSM-url]: https://www.openstreetmap.org/
[OSM.org]: https://img.shields.io/badge/OpenStreetMap-7EBC6F?style=for-the-badge&logo=openstreetmap&logoColor=white

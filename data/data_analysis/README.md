# NYC DOT Traffic Speeds: EDA and Graph-Overlay Validity

Exploratory data analysis of the [NYC DOT Traffic Speeds](https://data.cityofnewyork.us/Transportation/DOT-Traffic-Speeds/i4gi-tjb9) dataset (i4gi-tjb9). It checks whether the dataset can be overlaid on the team's road graph to provide real traffic speeds as edge weights.

**Verdict: INVALID for overlaying on the graph.** DOT's sensors cover only highways. They don't touch the Canal Street extract at all and cover only 2.4% of the full NYC road network.

## Contents

| File | Description |
|---|---|
| `download_dot_speeds.py` | Downloads the data sample below from the NYC Open Data API |
| `dot_speeds_sample.csv.gz` | Raw readings for four Monday–Sunday weeks of 2025, one per season (978,879 rows) |
| `dot_segments.csv` | One row per road segment (124) with IDs and geometry |
| `figures/` | Charts produced by the notebook, including `overlay_all_graphs.png`, plus `dot_segments_map.html` (interactive map) |
| [`../../notebooks/nyc_dot_speeds_eda.ipynb`](../../notebooks/nyc_dot_speeds_eda.ipynb) | The full analysis |

## Reproducing

```sh
pip install pandas requests matplotlib jupyter folium   # plus the project's dependencies (networkx, osmnx)

# 1. Download the sample (about 5 minutes; skip if the data files are already here)
python data/data_analysis/download_dot_speeds.py

# 2. Run the notebook
jupyter notebook notebooks/nyc_dot_speeds_eda.ipynb     # then Run -> Run All Cells
```

Section 7.3 of the notebook downloads the NYC InstructOSM graphs from Hugging Face to check overlay coverage. Without internet access, it is skipped and the rest still runs.

### Why only four weeks?

The full archive has tens of millions of rows: one reading per segment every 5 minutes since 2017. One week is about 250,000 rows and includes every hour of every weekday, which is enough for peak/off-peak and weekday/weekend comparisons. One week per season (13–19 Jan, 7–13 Apr, 14–20 Jul, 13–19 Oct 2025) gives an indicative seasonal comparison.

## Dataset at a glance

| Column | Meaning |
|---|---|
| `id` | DOT segment ID (each segment is one-way) |
| `speed` | Average speed across the segment, mph |
| `travel_time` | Average time to traverse the segment, seconds |
| `status` | `0` = valid, `-101` = flagged / no data |
| `data_as_of` | Timestamp of the reading (local time) |
| `link_id`, `transcom_id` | DOT and TRANSCOM identifiers (not OpenStreetMap IDs) |
| `encoded_poly_line`, `link_points` | Segment geometry |

## Key findings

### Coverage
- **124 one-way segments, about 340 km**, almost all on expressways, bridges and tunnels (SIE, WSE, Cross Bronx, Van Wyck, Gowanus, FDR, BQE, ...). Local streets are essentially absent.
- Segments per borough: Queens 37, Manhattan 26, Staten Island 25, Bronx 24, Brooklyn 12.

### Data quality
- Readings arrive every **5 minutes**, with a median of 99–100% of expected readings delivered.
- **Only 73% of readings are valid.** All 0 mph readings (21%) are no-data placeholders (`status = -101`, `travel_time = 0`). Other `-101` readings are unreliable, with speeds up to 119 mph.
- **14 segments returned no valid data** in any sample week (e.g. Westside Highway, 12th Avenue, Verrazzano gantries).
- 3.6% of valid readings are per-segment outliers. 94% of them are unusually low speeds, i.e. real congestion rather than errors.
- **Geometry problems:** `link_points` is cut off at 255 characters for 68 segments, 19 encoded polylines are corrupted, and in 13 of 19 opposite-direction pairs both directions are drawn pointing the same way. Direction cannot be taken from the geometry.

### Temporal patterns (valid readings)

| Period | Median speed |
|---|---|
| Weekday AM peak (7–10) | 36.0 mph |
| Weekday PM peak (16–19) | **28.6 mph** |
| Weekday off-peak | 44.7 mph |
| Weekend | 44.7 mph |

- The **evening rush is the slowest**: segments are a median 25% slower than their own off-peak speed. The morning rush is milder (7%).
- **Weekends** have no morning dip but slow down midday and into the afternoon.
- **Winter was fastest** (median 44.7 mph), and summer and fall slowest (41.6 mph). This is indicative only, since each season is one week.
- **Correlations (Spearman):** speed vs travel time −0.69, travel time vs segment length +0.49, speed vs peak hours −0.20.

## Overlay validity

| Check | Result |
|---|---|
| Shared identifiers | ❌ None. DOT `link_id` / `transcom_id` don't match OSM `osmid`, and there is no crosswalk |
| Coordinate system | ✅ Both WGS84 (EPSG:4326) |
| Geometry quality | ⚠️ Cut-off, corrupted, and often drawn in the wrong direction |
| Data completeness | ⚠️ 73% of readings valid; 14 segments never valid |
| Spatial coverage | ❌ See below |
| Temporal join | ✅ Feasible as time-window snapshots (e.g. median speed per segment for "weekday PM peak") |

Spatial matching rule: a graph edge matches a DOT segment when at least 50% of the edge lies within 30 m of it and the two run parallel (within 45°). The matcher is verified in the notebook: edges drawn on a segment match 100%, and the same edges shifted 200 m match 0%.

| Graph | Edges matched | Edge length with a DOT speed | DOT segments on graph | Verdict |
|---|---|---|---|---|
| **Canal Street extract** (team graph) | 0 of 39 | 0% | 0 | ❌ **Invalid**: nearest DOT segment is 352 m away |
| NYC small | 245 of 3,577 | 11.4% | 14 | ❌ Invalid for a network-wide overlay |
| NYC medium (`data/new_york_medium`) | 692 of 34,248 | 3.2% | 34 | ❌ Invalid for a network-wide overlay |
| NYC large | 1,485 of 122,668 | 2.4% | 93 | ❌ Invalid for a network-wide overlay |

![Canal Street, NYC small, medium and large graphs: roads with DOT speed data in blue](figures/overlay_all_graphs.png)

*Roads with DOT speed data are blue; all other graph roads are gray. No DOT road touches the Canal Street extract (nearest is 352 m away). On the NYC graphs, only expressways, bridges and tunnels get a DOT speed.*

On the medium graph, DOT covers about a quarter of the highway (motorway/trunk) length but only 1% of all other roads. Several matched segments (12th Avenue, Westside Highway) never returned valid data in the sample weeks. On the large NYC graph, about 98% of edges would get no DOT speed. Some matched edges are service or frontage roads beside expressways, so 2.4% is an upper bound.

## Recommendation

- **Don't use DOT Traffic Speeds as edge weights** on the Canal Street graph or as network-wide weights on the NYC graphs.
- No dataset in the project provides real time-of-day speeds for the Canal Street streets. The GraphML's **`travel_time_min` / `speed_kmh`** attributes are **fixed values based on the posted speed limit** (20–25 mph here), not traffic. They can be used as an alternative edge weight (fastest legal route vs shortest route), but they don't capture congestion.
- DOT speeds are only usable for a **highway-only scenario on the large NYC graph**: use the notebook's spatial join, take direction from `link_name`, and drop flagged (`status = -101`) readings.

## Limitations

- Seasonal results rest on one week per season.
- Segment geometry comes from a single day (15 Oct 2025).
- Timestamps are assumed to be local NYC time.

## Source

NYC Department of Transportation, *DOT Traffic Speeds*, NYC Open Data, https://data.cityofnewyork.us/Transportation/DOT-Traffic-Speeds/i4gi-tjb9

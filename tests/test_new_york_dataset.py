"""Checks for the pinned expanded New York road graph, with no network access."""

import csv
import hashlib
import json
import math
from pathlib import Path

import networkx as nx
import pytest

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "new_york_medium"


def test_shared_dataset_integrity_and_direction(new_york_medium_graph):
    manifest = json.loads((DATA_DIR / "manifest.json").read_text())
    for name, expected in manifest["files_sha256"].items():
        assert hashlib.sha256((DATA_DIR / name).read_bytes()).hexdigest() == expected
    graph = new_york_medium_graph
    assert graph.is_directed()
    assert graph.is_multigraph()
    assert len(graph) == manifest["nodes"] == 14_847
    assert graph.number_of_edges() == manifest["directed_edges"] == 34_248
    assert len(max(nx.strongly_connected_components(graph), key=len)) == (
        manifest["largest_strong_component_nodes"]
    )
    assert graph.has_edge(42445489, 42439580)
    assert not graph.has_edge(42439580, 42445489)


with (DATA_DIR / "queries.csv").open(newline="") as file:
    QUERIES = list(csv.DictReader(file))


@pytest.mark.parametrize("query", QUERIES, ids=lambda q: "route-query-" + q["query_id"])
def test_shared_query_is_valid_in_expanded_graph(query, new_york_medium_graph):
    graph = new_york_medium_graph
    start, end = int(query["source"]), int(query["target"])
    path = nx.dijkstra_path(graph, start, end, weight="length")
    distance = nx.dijkstra_path_length(graph, start, end, weight="length")
    assert all(graph.has_edge(u, v) for u, v in zip(path, path[1:]))
    assert distance == pytest.approx(float(query["expected_min_distance_m"]))
    assert len(path) - 1 == int(query["expected_min_hops"])


def test_default_sample_route_is_about_one_mile_and_crosses_multiple_streets(
    new_york_medium_graph,
):
    graph = new_york_medium_graph
    query = next(q for q in QUERIES if q["query_id"] == "3")
    source, target = int(query["source"]), int(query["target"])
    path = nx.dijkstra_path(graph, source, target, weight="length")
    distance_m = nx.dijkstra_path_length(graph, source, target, weight="length")
    street_names = set()

    for u, v in zip(path, path[1:]):
        edge = min(
            graph.get_edge_data(u, v).values(),
            key=lambda data: float(data["length"]),
        )
        name = edge.get("name")
        if isinstance(name, list):
            street_names.update(name)
        elif name:
            street_names.add(name)

    assert 1609.344 <= distance_m <= 1.5 * 1609.344
    assert len(street_names) >= 5


def test_road_weights_and_bounded_geographic_coverage(new_york_medium_graph):
    graph = new_york_medium_graph
    for _, _, data in graph.edges(data=True):
        length = float(data["length"])
        assert math.isfinite(length)
        assert length >= 0

    longitudes = [float(data["x"]) for _, data in graph.nodes(data=True)]
    latitudes = [float(data["y"]) for _, data in graph.nodes(data=True)]
    assert all(math.isfinite(value) for value in longitudes + latitudes)
    assert min(longitudes) == pytest.approx(-74.1072, abs=0.001)
    assert max(longitudes) == pytest.approx(-73.9047, abs=0.001)
    assert min(latitudes) == pytest.approx(40.6360, abs=0.001)
    assert max(latitudes) == pytest.approx(40.7895, abs=0.001)

"""Checks for the exact shared Canal Street extract, with no network access."""

import csv
import hashlib
import json
from pathlib import Path

import networkx as nx
import pytest

from pathfinder.model.shortest_path import BellmanFord

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "canal_street"

if not DATA_DIR.is_dir():
    pytest.skip(
        "Canal Street data is committed separately by the dataset teammate; "
        "add data/canal_street to run these integration checks",
        allow_module_level=True,
    )


def load_graph():
    graph = nx.read_graphml(
        DATA_DIR / "streets.graphml", node_type=int, force_multigraph=True
    )
    # OSMnx converts this GraphML string attribute when the notebook loads it.
    for _, _, data in graph.edges(data=True):
        data["length"] = float(data["length"])
    return graph


def test_shared_dataset_integrity_and_direction():
    manifest = json.loads((DATA_DIR / "manifest.json").read_text())
    for name, expected in manifest["files_sha256"].items():
        assert hashlib.sha256((DATA_DIR / name).read_bytes()).hexdigest() == expected
    graph = load_graph()
    assert graph.is_directed()
    assert len(graph) == manifest["nodes"] == 23
    assert graph.number_of_edges() == manifest["directed_edges"] == 39
    assert nx.is_strongly_connected(graph)
    assert graph.has_edge(42445489, 42439580)
    assert not graph.has_edge(42439580, 42445489)


with (DATA_DIR / "queries.csv").open(newline="") as file:
    QUERIES = list(csv.DictReader(file))


@pytest.mark.parametrize("query", QUERIES, ids=lambda q: "team-query-" + q["query_id"])
def test_bellman_ford_matches_shared_query(query):
    graph = load_graph()
    start, end = int(query["source"]), int(query["target"])
    result = BellmanFord(graph).find_shortest_path(start, end)
    assert result.path_found
    assert result.path[0] == start and result.path[-1] == end
    assert all(graph.has_edge(u, v) for u, v in zip(result.path, result.path[1:]))
    cost = sum(
        min(float(d["length"]) for d in graph[u][v].values())
        for u, v in zip(result.path, result.path[1:])
    )
    assert cost == pytest.approx(result.total_distance)
    assert cost == pytest.approx(float(query["expected_min_distance_m"]))
    assert cost == pytest.approx(
        nx.dijkstra_path_length(graph, start, end, weight="length")
    )
    assert nx.shortest_path_length(graph, start, end) == int(query["expected_min_hops"])

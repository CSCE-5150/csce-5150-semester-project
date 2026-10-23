"""Dijkstra tests: hand-built edge cases, synthetic road-like graphs, the shared
Canal Street queries (offline), and an opt-in check on the full NYC graphs.
"""
import csv
import math
import os
import random
from pathlib import Path

import networkx as nx
import pytest

from pathfinder.data_model.map import PathResult
from pathfinder.model.shortest_path import Dijkstra, PathfindingAlgorithm


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def path_cost(graph: nx.MultiDiGraph, path: list[int], weight: str = "length") -> float:
    """Sum of the cheapest edge between each consecutive pair; fails if an edge is missing."""
    total = 0.0
    for u, v in zip(path, path[1:]):
        assert graph.has_edge(u, v), f"path uses non-existent edge {u}->{v}"
        total += min(d[weight] for d in graph[u][v].values())
    return total


def road_like_graph(side: int, seed: int) -> nx.MultiDiGraph:
    """Grid 'city' with random lengths (m), ~25% one-way streets and some parallel edges."""
    rng = random.Random(seed)
    grid = nx.grid_2d_graph(side, side)
    g = nx.MultiDiGraph()
    index = {node: i for i, node in enumerate(grid.nodes)}
    g.add_nodes_from(index.values())
    for a, b in grid.edges:
        u, v = index[a], index[b]
        length = rng.uniform(20.0, 300.0)
        r = rng.random()
        if r < 0.125:
            g.add_edge(u, v, length=length)          # one-way u -> v
        elif r < 0.25:
            g.add_edge(v, u, length=length)          # one-way v -> u
        else:
            g.add_edge(u, v, length=length)
            g.add_edge(v, u, length=length)
        if rng.random() < 0.05:                      # parallel road, sometimes shorter
            g.add_edge(u, v, length=length * rng.uniform(0.5, 1.5))
    return g


def assert_matches_networkx(graph, algorithm, source, destination):
    result = algorithm.find_shortest_path(source, destination)
    try:
        expected = nx.dijkstra_path_length(graph, source, destination, weight="length")
    except nx.NetworkXNoPath:
        assert result.path_found is False
        assert result.path == []
        assert math.isinf(result.total_distance)
        return result

    assert result.path_found is True
    assert result.path[0] == source and result.path[-1] == destination
    assert result.total_distance == pytest.approx(expected, rel=1e-9, abs=1e-6)
    # The path must be a real route whose edges add up to the reported cost.
    # Equal-cost routes may differ from NetworkX's, so compare costs, not paths.
    assert path_cost(graph, result.path) == pytest.approx(result.total_distance, rel=1e-9, abs=1e-6)
    assert 1 <= result.nodes_explored <= graph.number_of_nodes()
    return result


# ---------------------------------------------------------------------------
# Small hand-checked graph
# ---------------------------------------------------------------------------
#
#        1 --(1)--> 2 --(1)--> 3
#        |                     ^
#        +--------(10)---------+       direct edge is longer than going via 2
#
#   1 -> 4 has two parallel edges (7 and 2); 4 -> 3 costs 5.
#   3 -> 5 is one-way (5 cannot reach 3). Node 6 is isolated.

@pytest.fixture
def small_graph() -> nx.MultiDiGraph:
    g = nx.MultiDiGraph()
    g.add_edge(1, 2, length=1.0)
    g.add_edge(2, 3, length=1.0)
    g.add_edge(1, 3, length=10.0)
    g.add_edge(1, 4, length=7.0)
    g.add_edge(1, 4, length=2.0)
    g.add_edge(4, 3, length=5.0)
    g.add_edge(3, 5, length=4.0)
    g.add_node(6)
    return g


def test_is_a_pathfinding_algorithm(small_graph):
    assert isinstance(Dijkstra(small_graph), PathfindingAlgorithm)


def test_prefers_cheaper_multi_hop_route(small_graph):
    result = Dijkstra(small_graph).find_shortest_path(1, 3)
    assert isinstance(result, PathResult)
    assert result.algorithm == "Dijkstra"
    assert result.source == 1 and result.destination == 3
    assert result.path == [1, 2, 3]
    assert result.total_distance == 2.0
    assert result.path_found is True
    assert result.execution_time_ms >= 0.0


def test_uses_cheapest_parallel_edge(small_graph):
    result = Dijkstra(small_graph).find_shortest_path(1, 4)
    assert result.path == [1, 4]
    assert result.total_distance == 2.0


def test_respects_one_way_edges(small_graph):
    assert Dijkstra(small_graph).find_shortest_path(1, 5).total_distance == 6.0
    back = Dijkstra(small_graph).find_shortest_path(5, 3)
    assert back.path_found is False


def test_unreachable_destination(small_graph):
    result = Dijkstra(small_graph).find_shortest_path(1, 6)
    assert result.path_found is False
    assert result.path == []
    assert math.isinf(result.total_distance)
    # Every node reachable from 1 was settled before giving up: 1, 2, 3, 4, 5.
    assert result.nodes_explored == 5


def test_source_equals_destination(small_graph):
    result = Dijkstra(small_graph).find_shortest_path(2, 2)
    assert result.path == [2]
    assert result.total_distance == 0.0
    assert result.path_found is True
    assert result.nodes_explored == 1


def test_stops_early_at_destination(small_graph):
    # 1 is settled, then 2 (dist 1), then 2 is the destination -> stop.
    result = Dijkstra(small_graph).find_shortest_path(1, 2)
    assert result.nodes_explored == 2


def test_unknown_node_raises(small_graph):
    with pytest.raises(nx.NodeNotFound):
        Dijkstra(small_graph).find_shortest_path(1, 999)
    with pytest.raises(nx.NodeNotFound):
        Dijkstra(small_graph).find_shortest_path(999, 1)


def test_zero_weight_edges_allowed():
    g = nx.DiGraph()
    g.add_edge("a", "b", length=0.0)
    g.add_edge("b", "c", length=0.0)
    result = Dijkstra(g).find_shortest_path("a", "c")
    assert result.path == ["a", "b", "c"]
    assert result.total_distance == 0.0


# ---------------------------------------------------------------------------
# Invalid weights are rejected
# ---------------------------------------------------------------------------

def test_rejects_negative_weight(small_graph):
    small_graph.add_edge(5, 6, length=-1.0)
    with pytest.raises(ValueError, match="negative weight"):
        Dijkstra(small_graph)


def test_rejects_negative_parallel_edge(small_graph):
    small_graph.add_edge(1, 2, length=-0.5)   # hidden behind a valid parallel edge
    with pytest.raises(ValueError, match="negative weight"):
        Dijkstra(small_graph)


def test_rejects_missing_weight(small_graph):
    small_graph.add_edge(5, 6)
    with pytest.raises(ValueError, match="no 'length' attribute"):
        Dijkstra(small_graph)


def test_rejects_nan_weight(small_graph):
    small_graph.add_edge(5, 6, length=float("nan"))
    with pytest.raises(ValueError, match="NaN"):
        Dijkstra(small_graph)


# Same invalid lengths that Bellman-Ford rejects (see test_bellman_ford.py).
@pytest.mark.parametrize(
    "bad_length",
    [None, "bad", float("inf"), float("-inf"), True, False],
    ids=["None", "non-numeric-string", "inf", "-inf", "True", "False"],
)
def test_rejects_same_invalid_lengths_as_bellman_ford(small_graph, bad_length):
    small_graph.add_edge(5, 6, length=bad_length)
    with pytest.raises(ValueError, match="length"):
        Dijkstra(small_graph)


def test_accepts_numeric_string_lengths():
    # nx.read_graphml (without OSMnx) loads lengths as strings like "51.39".
    g = nx.DiGraph()
    g.add_edge(0, 1, length="2.5")
    g.add_edge(1, 2, length="0")
    result = Dijkstra(g).find_shortest_path(0, 2)
    assert result.path == [0, 1, 2]
    assert result.total_distance == 2.5


# ---------------------------------------------------------------------------
# Other graph types
# ---------------------------------------------------------------------------

def test_simple_digraph_and_custom_weight():
    g = nx.DiGraph()
    g.add_edge(0, 1, cost=4)
    g.add_edge(0, 2, cost=1)
    g.add_edge(2, 1, cost=2)
    result = Dijkstra(g, weight="cost").find_shortest_path(0, 1)
    assert result.path == [0, 2, 1]
    assert result.total_distance == 3.0


def test_undirected_graph_goes_both_ways():
    g = nx.Graph()
    g.add_edge(0, 1, length=3.0)
    g.add_edge(1, 2, length=4.0)
    assert Dijkstra(g).find_shortest_path(2, 0).path == [2, 1, 0]


# ---------------------------------------------------------------------------
# Agreement with NetworkX at the dataset's three scales
# ---------------------------------------------------------------------------
# side^2 nodes: 45^2 = 2,025 (small), 123^2 = 15,129 (medium), 224^2 = 50,176 (large)

@pytest.mark.parametrize(
    "side, queries",
    [(45, 30), (123, 15), (224, 8)],
    ids=["small", "medium", "large"],
)
def test_matches_networkx_on_road_like_graphs(side, queries):
    graph = road_like_graph(side, seed=side)
    algorithm = Dijkstra(graph)
    rng = random.Random(0)
    nodes = list(graph.nodes)
    found = 0
    for _ in range(queries):
        result = assert_matches_networkx(graph, algorithm, rng.choice(nodes), rng.choice(nodes))
        found += result.path_found
    assert found > 0, "no reachable pairs were tested"


def test_matches_networkx_on_random_sparse_digraphs():
    """Random sparse digraphs have many unreachable pairs, so that branch is covered too."""
    rng = random.Random(42)
    for seed in range(20):
        g = nx.MultiDiGraph(nx.gnp_random_graph(60, 0.04, seed=seed, directed=True))
        for u, v, k in g.edges(keys=True):
            g.edges[u, v, k]["length"] = rng.uniform(0, 100)
        algorithm = Dijkstra(g)
        for _ in range(10):
            assert_matches_networkx(g, algorithm, rng.randrange(60), rng.randrange(60))


# ---------------------------------------------------------------------------
# Shared Canal Street dataset (data/canal_street) and optional full NYC graphs
# ---------------------------------------------------------------------------

CANAL_STREET_DIR = Path(__file__).resolve().parents[1] / "data" / "canal_street"


def _canal_street_queries():
    if not CANAL_STREET_DIR.is_dir():
        return []
    with (CANAL_STREET_DIR / "queries.csv").open(newline="") as file:
        return list(csv.DictReader(file))


@pytest.mark.skipif(not CANAL_STREET_DIR.is_dir(), reason="data/canal_street not present")
@pytest.mark.parametrize("query", _canal_street_queries(), ids=lambda q: "team-query-" + q["query_id"])
def test_dijkstra_matches_shared_canal_street_query(query):
    """Dijkstra returns the expected optimal route for each shared Canal Street query (offline)."""
    graph = nx.read_graphml(
        CANAL_STREET_DIR / "streets.graphml", node_type=int, force_multigraph=True
    )
    source, destination = int(query["source"]), int(query["target"])

    result = Dijkstra(graph).find_shortest_path(source, destination)

    assert isinstance(result, PathResult)
    assert result.algorithm == "Dijkstra"
    assert result.path_found is True
    assert result.path[0] == source and result.path[-1] == destination
    assert all(graph.has_edge(u, v) for u, v in zip(result.path, result.path[1:]))
    assert result.total_distance == pytest.approx(float(query["expected_min_distance_m"]))
    # GraphML lengths load as strings here, so give NetworkX the cheapest parallel edge as a float.
    assert result.total_distance == pytest.approx(
        nx.dijkstra_path_length(
            graph, source, destination,
            weight=lambda u, v, d: min(float(e["length"]) for e in d.values()),
        )
    )
    assert 1 <= result.nodes_explored <= graph.number_of_nodes()


@pytest.mark.skipif(
    not os.getenv("PATHFINDER_RUN_NYC"),
    reason="Set PATHFINDER_RUN_NYC=1 to check Dijkstra on the full NYC small/medium/large graphs",
)
def test_dijkstra_new_york_all_sizes():
    """Optional: Dijkstra matches NetworkX on every NYC graph size (downloads from Hugging Face)."""
    from pathfinder.dao.map import NetworkXGraphDAO

    lister = NetworkXGraphDAO(graph=nx.MultiDiGraph())  # empty graph: list files without loading one
    filenames = lister.list_graphs("new_york")
    assert filenames, "no GraphML files found for new_york"
    rng = random.Random(0)

    for filename in filenames:
        graph = NetworkXGraphDAO(city="new_york", filename=filename).get_graph()
        algorithm = Dijkstra(graph)
        nodes = list(graph.nodes)

        reachable_checked = 0
        while reachable_checked < 5:
            source, destination = rng.choice(nodes), rng.choice(nodes)
            result = algorithm.find_shortest_path(source, destination)

            if not nx.has_path(graph, source, destination):
                assert result.path_found is False
                assert math.isinf(result.total_distance)
                continue

            expected = nx.dijkstra_path_length(graph, source, destination, weight="length")
            assert result.path_found, filename
            assert result.total_distance == pytest.approx(expected, rel=1e-8, abs=1e-6), filename
            assert all(graph.has_edge(u, v) for u, v in zip(result.path, result.path[1:])), filename
            reachable_checked += 1

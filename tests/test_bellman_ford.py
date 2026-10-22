"""Offline correctness tests plus an opt-in InstructOSM integration test."""

import math
import os

import networkx as nx
import pytest

from pathfinder.model.shortest_path import BellmanFord


def assert_reference(graph, source, target):
    before = nx.node_link_data(graph)
    result = BellmanFord(graph).find_shortest_path(source, target)
    expected = nx.dijkstra_path_length(graph, source, target, weight="length")
    assert result.algorithm == "BellmanFord"
    assert (result.source, result.destination) == (source, target)
    assert result.path_found
    assert result.path[0] == source and result.path[-1] == target
    assert all(graph.has_edge(u, v) for u, v in zip(result.path, result.path[1:]))
    assert result.total_distance == pytest.approx(expected)
    cost = sum(
        min(float(d["length"]) for d in graph[u][v].values())
        if graph.is_multigraph()
        else float(graph[u][v]["length"])
        for u, v in zip(result.path, result.path[1:])
    )
    assert cost == pytest.approx(result.total_distance)
    assert result.execution_time_ms >= 0
    assert 1 <= result.nodes_explored <= len(graph)
    assert nx.node_link_data(graph) == before
    return result


@pytest.mark.parametrize(
    "graph_type", [nx.Graph, nx.DiGraph, nx.MultiGraph, nx.MultiDiGraph]
)
def test_supported_graphs_and_parallel_roads(graph_type):
    graph = graph_type()
    graph.add_edge(0, 1, length=10)
    if graph.is_multigraph():
        graph.add_edge(0, 1, length=20)
        graph.add_edge(0, 1, length=2)
    graph.add_edge(1, 2, length=3)
    graph.add_edge(0, 2, length=30)
    assert_reference(graph, 0, 2)


def test_requires_later_passes_and_does_not_stop_at_first_target_distance():
    graph = nx.DiGraph()
    graph.add_nodes_from([4, 3, 2, 1, 0])  # Reverse order requires repeated passes.
    graph.add_weighted_edges_from(
        [(0, 4, 100), (0, 1, 2), (1, 2, 2), (2, 3, 2), (3, 4, 2)], weight="length"
    )
    result = assert_reference(graph, 0, 4)
    assert result.path == [0, 1, 2, 3, 4]
    assert result.total_distance == 8


def test_unreachable_destination_and_one_way_restriction():
    graph = nx.DiGraph()
    graph.add_edge(0, 1, length=5)
    result = BellmanFord(graph).find_shortest_path(1, 0)
    assert not result.path_found
    assert result.path == []
    assert math.isinf(result.total_distance)
    assert result.nodes_explored == 1


def test_identical_source_and_destination():
    graph = nx.DiGraph()
    graph.add_node(42)
    result = assert_reference(graph, 42, 42)
    assert result.path == [42]
    assert result.total_distance == 0
    assert result.nodes_explored == 1


@pytest.mark.parametrize("source,target", [(99, 0), (0, 99)])
def test_missing_nodes(source, target):
    graph = nx.Graph()
    graph.add_node(0)
    with pytest.raises(nx.NodeNotFound):
        BellmanFord(graph).find_shortest_path(source, target)


@pytest.mark.parametrize(
    "attributes",
    [
        {},
        {"length": None},
        {"length": "bad"},
        {"length": math.nan},
        {"length": math.inf},
        {"length": -1},
        {"length": True},
    ],
)
def test_invalid_road_lengths(attributes):
    graph = nx.DiGraph()
    graph.add_edge(0, 1, **attributes)
    with pytest.raises(ValueError, match="length"):
        BellmanFord(graph).find_shortest_path(0, 1)


def test_numeric_strings_zero_lengths_and_no_parent_cycle():
    graph = nx.MultiDiGraph()
    graph.add_edge(0, 1, length="0")
    graph.add_edge(1, 0, length=0)
    graph.add_edge(1, 2, length="2.5")
    result = BellmanFord(graph).find_shortest_path(0, 2)
    assert result.path == [0, 1, 2]
    assert result.total_distance == 2.5
    assert result.path_found


def test_explored_nodes_are_distinct_reachable_processed_vertices():
    graph = nx.DiGraph()
    graph.add_weighted_edges_from([(0, 1, 2), (1, 2, 3), (3, 4, 1)], weight="length")
    result = assert_reference(graph, 0, 2)
    assert result.nodes_explored == 3


@pytest.mark.parametrize("seed", range(5))
def test_generated_road_graphs_match_dijkstra(seed):
    graph = nx.gnp_random_graph(15, 0.18, seed=seed, directed=True)
    for u, v in graph.edges:
        graph[u][v]["length"] = ((u + 1) * (v + 3) % 23) / 2
    for source in [0, 5, 10]:
        for target in [1, 7, 14]:
            if nx.has_path(graph, source, target):
                assert_reference(graph, source, target)
            else:
                assert (
                    not BellmanFord(graph).find_shortest_path(source, target).path_found
                )


@pytest.mark.skipif(
    not os.getenv("PATHFINDER_GRAPHML_FILENAME"),
    reason="Set PATHFINDER_GRAPHML_FILENAME to select a real InstructOSM graph",
)
def test_instructosm_road_graph():
    from pathfinder.dao.map import NetworkXGraphDAO

    graph = NetworkXGraphDAO(
        filename=os.environ["PATHFINDER_GRAPHML_FILENAME"]
    ).get_graph()
    source = next(iter(graph))
    reachable = nx.single_source_shortest_path_length(graph, source, cutoff=20)
    target = max(reachable, key=reachable.get)
    assert target != source, "Choose a source with a reachable road connection"
    assert_reference(graph, source, target)

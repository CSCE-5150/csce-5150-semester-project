import pytest
import networkx as nx

from pathfinder.model.shortest_path import (
    AStar,
    BellmanFord,
    Dijkstra,
    MockPathfinding,
    PathfindingAlgorithm,
)
from pathfinder.data_model.map import PathResult


def test_mock_pathfinding():
    graph = nx.path_graph(2)

    source, destination = list(graph.nodes)[:2]

    algorithm: PathfindingAlgorithm = MockPathfinding(graph)

    result = algorithm.find_shortest_path(source, destination)

    assert isinstance(result, PathResult)
    assert result.algorithm == "MockPathfinding"
    assert result.source == source
    assert result.destination == destination
    assert result.path == [source, destination]
    assert result.total_distance == 100.0
    assert result.execution_time_ms == 1.5
    assert result.nodes_explored == 2
    assert result.path_found is True


def test_astar():
    graph = nx.DiGraph()
    graph.add_weighted_edges_from([(0, 1, 10), (0, 2, 3), (2, 1, 4)], weight="length")
    result = AStar(graph).find_shortest_path(0, 1)
    assert isinstance(result, PathResult)
    assert result.path == [0, 2, 1]
    assert result.total_distance == 7
    assert result.path_found


def test_dijkstra():
    graph = nx.DiGraph()
    graph.add_weighted_edges_from([(0, 1, 10), (0, 2, 3), (2, 1, 4)], weight="length")
    result = Dijkstra(graph).find_shortest_path(0, 1)
    assert isinstance(result, PathResult)
    assert result.path == [0, 2, 1]
    assert result.total_distance == 7
    assert result.path_found


def test_bellman_ford():
    graph = nx.DiGraph()
    graph.add_weighted_edges_from([(0, 1, 10), (0, 2, 3), (2, 1, 4)], weight="length")
    result = BellmanFord(graph).find_shortest_path(0, 1)
    assert isinstance(result, PathResult)
    assert result.path == [0, 2, 1]
    assert result.total_distance == 7
    assert result.path_found

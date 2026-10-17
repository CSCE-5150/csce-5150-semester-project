import pytest

from pathfinder.model.shortest_path import (AStar, Dijkstra, BellmanFord, MockPathfinding, PathfindingAlgorithm)
from pathfinder.data_model.map import PathResult


def test_mock_pathfinding(graph):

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


@pytest.mark.skip(reason="A* not implemented")
def test_astar(graph):
    pass


@pytest.mark.skip(reason="Dijkstra not implemented")
def test_dijkstra(graph):
    pass


@pytest.mark.skip(reason="Bellman-Ford not implemented")
def test_bellman_ford(graph):
    pass

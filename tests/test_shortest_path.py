import pytest
import networkx as nx

from pathfinder.model.shortest_path import (
    BellmanFord,
    MockPathfinding,
    PathfindingAlgorithm,
)
from pathfinder.data_model.map import PathResult
from pathfinder.dao.map import NetworkXGraphDAO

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


@pytest.mark.skip(reason="A* not implemented")
def test_astar(graph):
    pass


def test_dijkstra(dao):
    """Dijkstra matches NetworkX on every real NYC graph (small, medium and large)."""
    import math
    import random
    import networkx as nx

    filenames = dao.list_graphs("new_york")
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
            assert isinstance(result, PathResult)
            assert result.path_found, filename
            assert result.path[0] == source and result.path[-1] == destination
            assert result.total_distance == pytest.approx(expected, rel=1e-8, abs=1e-6), filename
            assert all(graph.has_edge(u, v) for u, v in zip(result.path, result.path[1:])), filename
            assert 1 <= result.nodes_explored <= graph.number_of_nodes()
            reachable_checked += 1


def test_bellman_ford():
    graph = nx.DiGraph()
    graph.add_weighted_edges_from([(0, 1, 10), (0, 2, 3), (2, 1, 4)], weight="length")
    result = BellmanFord(graph).find_shortest_path(0, 1)
    assert isinstance(result, PathResult)
    assert result.path == [0, 2, 1]
    assert result.total_distance == 7
    assert result.path_found

import math
import networkx as nx
import pytest

def test_astar_path_found(astar, source_destination):
    source, destination = source_destination

    result = astar.find_shortest_path(source, destination)

    assert result.path_found
    assert result.path[0] == source
    assert result.path[-1] == destination


def test_astar_optimality(graph, astar, source_destination):
    source, destination = source_destination

    result = astar.find_shortest_path(source, destination)

    expected = nx.dijkstra_path_length(
        graph,
        source,
        destination,
        weight="length"
    )

    assert result.path_found
    assert result.total_distance == pytest.approx(expected)


def test_astar_valid_edges(graph, astar, source_destination):
    source, destination = source_destination

    result = astar.find_shortest_path(source, destination)

    assert result.path_found

    assert all(
        graph.has_edge(u, v)
        for u, v in zip(result.path, result.path[1:])
    )


def test_astar_path_distance(astar, source_destination):
    source, destination = source_destination

    result = astar.find_shortest_path(source, destination)

    calculated_distance = sum(
        astar.get_edge_weight(u, v)
        for u, v in zip(result.path, result.path[1:])
    )

    assert calculated_distance == pytest.approx(
        result.total_distance
    )


def test_astar_execution_time(astar, source_destination):
    source, destination = source_destination

    result = astar.find_shortest_path(source, destination)

    assert result.execution_time_ms >= 0
    assert math.isfinite(result.execution_time_ms)


def test_astar_nodes_explored(graph, astar, source_destination):
    source, destination = source_destination

    result = astar.find_shortest_path(source, destination)

    assert 1 <= result.nodes_explored <= len(graph)


def test_astar_same_source_destination(graph, astar):
    source = next(iter(graph.nodes))

    result = astar.find_shortest_path(source, source)

    assert result.path_found
    assert result.path == [source]
    assert result.total_distance == 0
    assert result.nodes_explored == 1


def test_astar_invalid_source(graph, astar):
    destination = next(iter(graph.nodes))
    invalid_source = object()

    with pytest.raises(nx.NodeNotFound):
        astar.find_shortest_path(
            invalid_source,
            destination
        )


def test_astar_invalid_destination(graph, astar):
    source = next(iter(graph.nodes))
    invalid_destination = object()

    with pytest.raises(nx.NodeNotFound):
        astar.find_shortest_path(
            source,
            invalid_destination
        )


def test_astar_metadata(astar, source_destination):
    source, destination = source_destination

    result = astar.find_shortest_path(source, destination)

    assert result.algorithm == "AStar"
    assert result.source == source
    assert result.destination == destination
    assert isinstance(result.path, list)
    assert isinstance(result.total_distance, float)
    assert isinstance(result.execution_time_ms, float)
    assert isinstance(result.nodes_explored, int)
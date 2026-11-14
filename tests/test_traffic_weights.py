from datetime import datetime, timedelta, timezone
import math

import networkx as nx
import pytest

from pathfinder.model.shortest_path import AStar, BellmanFord, Dijkstra
from pathfinder.model.traffic_weights import TrafficObservation, apply_traffic_weights


AT = datetime(2026, 11, 5, 12, tzinfo=timezone.utc)


def routing_graph():
    graph = nx.MultiDiGraph()
    # The upper route is shorter by distance; the lower route is faster when
    # traffic on the upper route slows down.
    graph.add_edge(0, 1, key="a", length=100, road="slow")
    graph.add_edge(1, 3, key="b", length=100, road="slow")
    graph.add_edge(0, 2, key="c", length=250, road="fast")
    graph.add_edge(2, 3, key="d", length=250, road="fast")
    return graph


def traffic_graph(graph=None, observations=None, **kwargs):
    return apply_traffic_weights(
        graph or routing_graph(),
        observations or [],
        at=AT,
        default_speed_kph=60,
        **kwargs,
    )


@pytest.mark.parametrize("algorithm", [Dijkstra, AStar, BellmanFord])
def test_traffic_weights_change_fastest_route_without_changing_distance_default(algorithm):
    original = routing_graph()
    observations = [
        TrafficObservation(0, 1, AT, speed_kph=5, key="a"),
        TrafficObservation(1, 3, AT, speed_kph=5, key="b"),
        TrafficObservation(0, 2, AT, speed_kph=60, key="c"),
        TrafficObservation(2, 3, AT, speed_kph=60, key="d"),
    ]
    weighted = traffic_graph(original, observations)

    assert Dijkstra(original).find_shortest_path(0, 3).path == [0, 1, 3]
    result = algorithm(weighted, weight="travel_time_s").find_shortest_path(0, 3)
    assert result.path == [0, 2, 3]
    assert result.total_distance == pytest.approx(30.0)
    assert all("length" in data for *_, data in original.edges(data=True))
    assert all("travel_time_s" not in data for *_, data in original.edges(data=True))


def test_latest_observation_at_or_before_time_is_used():
    graph = nx.DiGraph()
    graph.add_edge("a", "b", length=1000)
    weighted = apply_traffic_weights(
        graph,
        [
            TrafficObservation("a", "b", AT - timedelta(minutes=5), speed_kph=10),
            TrafficObservation("a", "b", AT + timedelta(minutes=1), speed_kph=1),
        ],
        at=AT,
        default_speed_kph=50,
    )
    assert weighted["a"]["b"]["travel_time_s"] == pytest.approx(360)


def test_stale_observation_falls_back_to_default_speed():
    graph = nx.DiGraph()
    graph.add_edge(0, 1, length=1000)
    weighted = apply_traffic_weights(
        graph,
        [TrafficObservation(0, 1, AT - timedelta(hours=2), speed_kph=10)],
        at=AT,
        default_speed_kph=50,
        max_age=timedelta(minutes=15),
    )
    assert weighted[0][1]["travel_time_s"] == pytest.approx(72)


def test_direct_travel_time_observation_is_used():
    graph = nx.DiGraph()
    graph.add_edge(0, 1, length=1000)
    weighted = apply_traffic_weights(
        graph,
        [TrafficObservation(0, 1, AT, travel_time_s=42)],
        at=AT,
        default_speed_kph=50,
    )
    assert weighted[0][1]["travel_time_s"] == 42


def test_closure_removes_only_the_matching_parallel_edge():
    graph = routing_graph()
    weighted = traffic_graph(
        graph,
        [TrafficObservation(0, 1, AT, closed=True, key="a")],
    )
    assert not weighted.has_edge(0, 1, "a")
    assert graph.has_edge(0, 1, "a")
    assert nx.has_path(weighted, 0, 3)


@pytest.mark.parametrize("speed", [None, 0, -1, math.inf, math.nan, True, "bad"])
def test_invalid_open_observation_speed_is_rejected(speed):
    with pytest.raises(ValueError, match="speed"):
        traffic_graph(observations=[TrafficObservation(0, 1, AT, speed_kph=speed, key="a")])


def test_closed_observation_does_not_need_a_speed():
    weighted = traffic_graph(observations=[TrafficObservation(0, 1, AT, closed=True, key="a")])
    assert not weighted.has_edge(0, 1, "a")


def test_invalid_lengths_and_non_traffic_inputs_fail_clearly():
    graph = nx.DiGraph()
    graph.add_edge(0, 1, length=math.inf)
    with pytest.raises(ValueError, match="length"):
        apply_traffic_weights(graph, [], at=AT, default_speed_kph=30)
    with pytest.raises(TypeError, match="TrafficObservation"):
        apply_traffic_weights(graph, [{"u": 0}], at=AT, default_speed_kph=30)


@pytest.mark.parametrize("travel_time", [-1, math.inf, math.nan, True, "bad"])
def test_invalid_direct_travel_time_is_rejected(travel_time):
    graph = nx.DiGraph()
    graph.add_edge(0, 1, length=1000)
    with pytest.raises(ValueError, match="travel time"):
        apply_traffic_weights(
            graph,
            [TrafficObservation(0, 1, AT, travel_time_s=travel_time)],
            at=AT,
            default_speed_kph=30,
        )

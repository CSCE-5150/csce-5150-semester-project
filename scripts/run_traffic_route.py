"""Compare distance and travel-time routes on the bundled NYC road graph."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path

import networkx as nx

from pathfinder.model.shortest_path import Dijkstra
from pathfinder.model.traffic_weights import TrafficObservation, apply_traffic_weights

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GRAPH = PROJECT_ROOT / "data" / "new_york_medium" / "streets.graphml"
DEFAULT_QUERIES = PROJECT_ROOT / "data" / "new_york_medium" / "queries.csv"


def load_query(queries_path: Path, query_id: str) -> tuple[int, int]:
    with queries_path.open(newline="", encoding="utf-8") as file:
        for query in csv.DictReader(file):
            if query["query_id"] == query_id:
                return int(query["source"]), int(query["target"])
    raise ValueError(f"Query {query_id!r} was not found in {queries_path}")


def traffic_observations(graph: nx.Graph, timestamp: str) -> list[TrafficObservation]:
    observations = []
    if graph.is_multigraph():
        edges = graph.edges(keys=True, data=True)
    else:
        edges = ((u, v, None, attributes) for u, v, attributes in graph.edges(data=True))
    for u, v, key, attributes in edges:
        speed = attributes.get("speed_kmh")
        if speed not in (None, ""):
            observations.append(
                TrafficObservation(u, v, timestamp, speed_kph=float(speed), key=key)
            )
            continue

        travel_time_min = attributes.get("travel_time_min")
        if travel_time_min not in (None, ""):
            observations.append(
                TrafficObservation(
                    u,
                    v,
                    timestamp,
                    travel_time_s=float(travel_time_min) * 60,
                    key=key,
                )
            )
    return observations


def path_distance_m(graph: nx.Graph, path: list[int]) -> float:
    distance = 0.0
    for u, v in zip(path, path[1:]):
        edge_data = graph.get_edge_data(u, v)
        if graph.is_multigraph():
            distance += min(float(data["length"]) for data in edge_data.values())
        else:
            distance += float(edge_data["length"])
    return distance


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare shortest-distance and fastest-time routes on the bundled NYC GraphML network."
    )
    parser.add_argument("--query", default="3", help="queries.csv query ID (default: 3)")
    parser.add_argument("--graph", type=Path, default=DEFAULT_GRAPH, help="GraphML road network")
    parser.add_argument("--queries", type=Path, default=DEFAULT_QUERIES, help="Route query CSV")
    parser.add_argument(
        "--default-speed-kph",
        type=float,
        default=30.0,
        help="Fallback speed for edges without stored speed or travel time",
    )
    args = parser.parse_args()

    graph = nx.read_graphml(args.graph, node_type=int, edge_key_type=int)
    source, destination = load_query(args.queries, args.query)
    timestamp = datetime.now(timezone.utc).isoformat()
    observations = traffic_observations(graph, timestamp)
    weighted_graph = apply_traffic_weights(
        graph,
        observations,
        at=timestamp,
        default_speed_kph=args.default_speed_kph,
    )

    distance_result = Dijkstra(graph, weight="length").find_shortest_path(
        source, destination
    )
    time_result = Dijkstra(weighted_graph, weight="travel_time_s").find_shortest_path(
        source, destination
    )

    print(f"Graph: {args.graph}")
    print(f"Query {args.query}: {source} -> {destination}")
    print(
        "Traffic source: static speed_kmh/travel_time_min attributes in the bundled GraphML; "
        "this dataset has no observation timestamps."
    )
    print(f"Traffic observations used: {len(observations)} / {graph.number_of_edges()} edges")
    print(f"Shortest-distance route ({len(distance_result.path) - 1} road segments):")
    print(f"  path: {distance_result.path}")
    print(f"  distance: {distance_result.total_distance:.2f} m")
    print(f"Fastest-time route ({len(time_result.path) - 1} road segments):")
    print(f"  path: {time_result.path}")
    print(f"  distance: {path_distance_m(graph, time_result.path):.2f} m")
    print(f"  estimated travel time: {time_result.total_distance:.2f} s")
    print(f"Same route: {distance_result.path == time_result.path}")


if __name__ == "__main__":
    main()

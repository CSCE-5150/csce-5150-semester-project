from abc import ABC, abstractmethod
import heapq
import math
import time
from time import perf_counter

import networkx as nx

from pathfinder.data_model.map import PathResult


class PathfindingAlgorithm(ABC):

    def __init__(self, graph: nx.Graph):
        self.graph = graph

    @abstractmethod
    def find_shortest_path(self, source: int, destination: int) -> PathResult:
        pass


class AStar(PathfindingAlgorithm):

    def find_shortest_path(self, source: int, destination: int) -> PathResult:
        raise NotImplementedError


class Dijkstra(PathfindingAlgorithm):
    name = "Dijkstra"

    def __init__(self, graph: nx.Graph, weight: str = "length"):
        super().__init__(graph)
        self.weight = weight
        self._adj = self._build_adjacency(graph, weight)

    @staticmethod
    def _build_adjacency(graph: nx.Graph, weight: str) -> dict[int, list[tuple[int, float]]]:
        is_multi = graph.is_multigraph()
        adj: dict[int, list[tuple[int, float]]] = {}

        for u, neighbors in graph.adjacency():
            out: list[tuple[int, float]] = []
            for v, data in neighbors.items():
                edge_attrs = data.values() if is_multi else (data,)
                best = math.inf
                for attrs in edge_attrs:
                    if weight not in attrs:
                        raise ValueError(f"Edge ({u}, {v}) has no '{weight}' attribute")
                    raw = attrs[weight]
                    if raw is None or isinstance(raw, bool):
                        raise ValueError(f"Edge ({u}, {v}) needs a numeric '{weight}', got {raw!r}")
                    try:
                        w = float(raw)
                    except (TypeError, ValueError) as exc:
                        raise ValueError(
                            f"Edge ({u}, {v}) needs a numeric '{weight}', got {raw!r}"
                        ) from exc
                    if math.isnan(w):
                        raise ValueError(f"Edge ({u}, {v}) has a NaN '{weight}'")
                    if math.isinf(w):
                        raise ValueError(f"Edge ({u}, {v}) has an infinite '{weight}'")
                    if w < 0:
                        raise ValueError(
                            f"Edge ({u}, {v}) has negative weight {w}; Dijkstra requires "
                            "nonnegative edge weights (use Bellman-Ford instead)"
                        )
                    best = min(best, w)
                out.append((v, best))
            adj[u] = out

        return adj
    
    def find_shortest_path(self, source: int, destination: int) -> PathResult:
        for node in (source, destination):
            if node not in self._adj:
                raise nx.NodeNotFound(f"Node {node} is not in the graph")

        start = time.perf_counter()

        adj = self._adj
        dist: dict[int, float] = {source: 0.0}
        parent: dict[int, int | None] = {source: None}
        settled: set[int] = set()
        heap: list[tuple[float, int]] = [(0.0, source)]

        while heap:
            d, u = heapq.heappop(heap)
            if u in settled:            
                continue
            settled.add(u)
            if u == destination:        
                break
            for v, w in adj[u]:         
                if v in settled:
                    continue
                nd = d + w
                if nd < dist.get(v, math.inf):
                    dist[v] = nd
                    parent[v] = u
                    heapq.heappush(heap, (nd, v))

        found = destination in settled
        path: list[int] = []
        if found:
            node: int | None = destination
            while node is not None:
                path.append(node)
                node = parent[node]
            path.reverse()

        elapsed_ms = (time.perf_counter() - start) * 1000

        return PathResult(algorithm=self.name,
                          source=source,
                          destination=destination,
                          path=path,
                          total_distance=dist[destination] if found else math.inf,
                          execution_time_ms=elapsed_ms,
                          nodes_explored=len(settled),
                          path_found=found)


class BellmanFord(PathfindingAlgorithm):
    """Edge-pass Bellman-Ford for finite, nonnegative road lengths in meters.

    Graph, DiGraph, MultiGraph and MultiDiGraph inputs are supported. Each
    parallel edge is considered, and directed adjacency preserves one-way roads.
    No edge-list copy is made: auxiliary storage is O(n). Distances are computed
    from the source to all reachable nodes before reconstructing one target path.
    """

    def find_shortest_path(self, source: int, destination: int) -> PathResult:
        started = perf_counter()
        graph = self.graph
        for node in (source, destination):
            if node not in graph:
                raise nx.NodeNotFound(f"Node {node!r} is not in the graph")

        # Do not silently use NetworkX's default weight of 1 for missing lengths.
        for u, v, data in graph.edges(data=True):
            try:
                length = float(data["length"])
            except (KeyError, TypeError, ValueError, OverflowError) as exc:
                raise ValueError(
                    f"Road {u!r} -> {v!r} needs a numeric 'length' in meters"
                ) from exc
            if (
                isinstance(data["length"], bool)
                or not math.isfinite(length)
                or length < 0
            ):
                raise ValueError(
                    f"Road {u!r} -> {v!r} needs a finite nonnegative 'length'"
                )

        distances = dict.fromkeys(graph, math.inf)
        distances[source] = 0.0
        parents = {}
        explored = set()
        multigraph = graph.is_multigraph()

        if source == destination:
            explored.add(source)
        else:
            for _ in range(len(graph) - 1):
                changed = False
                for u, neighbors in graph.adj.items():
                    if math.isinf(distances[u]):
                        continue
                    # Count each reachable processed vertex once, including sinks.
                    explored.add(u)
                    for v, edge_data in neighbors.items():
                        roads = edge_data.values() if multigraph else (edge_data,)
                        for road in roads:
                            candidate = distances[u] + float(road["length"])
                            if not math.isfinite(candidate):
                                raise OverflowError(
                                    "Accumulated road distance exceeds float range"
                                )
                            if candidate < distances[v]:
                                distances[v] = candidate
                                parents[v] = u
                                changed = True
                if not changed:
                    break

        path = []
        found = not math.isinf(distances[destination])
        if found:
            node = destination
            path.append(node)
            while node != source:
                node = parents[node]
                path.append(node)
            path.reverse()

        return PathResult(
            algorithm="BellmanFord",
            source=source,
            destination=destination,
            path=path,
            total_distance=distances[destination],
            execution_time_ms=(perf_counter() - started) * 1000,
            nodes_explored=len(explored),
            path_found=found,
        )


class MockPathfinding(PathfindingAlgorithm):

    def find_shortest_path(
        self,
        source: int,
        destination: int
    ) -> PathResult:

        return PathResult(algorithm="MockPathfinding",
                          source=source,
                          destination=destination,
                          path=[source, destination],
                          total_distance=100.0,
                          execution_time_ms=1.5,
                          nodes_explored=2,
                          path_found=True)

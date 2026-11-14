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

    def __init__(self, graph: nx.Graph, weight: str = "length"):
        super().__init__(graph)
        self.weight = weight

    @staticmethod
    def haversine(
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float
    ) -> float:
        """
        Calculate great-circle distance between two coordinates.

        Returns:
            Distance in meters.
        """

        radius = 6_371_000.0

        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)

        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = (
            math.sin(delta_phi / 2) ** 2
            + math.cos(phi1)
            * math.cos(phi2)
            * math.sin(delta_lambda / 2) ** 2
        )

        a = min(1.0, max(0.0, a))

        return 2 * radius * math.asin(math.sqrt(a))

    def heuristic(
        self,
        node: int,
        destination: int
    ) -> float:
        """
        Estimate remaining distance to destination.

        Uses Haversine distance when geographic coordinates
        are available. Otherwise returns zero.
        """

        node_data = self.graph.nodes[node]
        destination_data = self.graph.nodes[destination]

        # The geographic heuristic is in meters and is only a valid lower
        # bound for the default distance weight. For other cost units, use
        # Dijkstra-equivalent A* unless a suitable heuristic is added.
        if self.weight != "length":
            return 0.0

        required = ("x", "y")

        if not all(
            key in node_data and key in destination_data
            for key in required
        ):
            return 0.0

        return self.haversine(
            node_data["y"],
            node_data["x"],
            destination_data["y"],
            destination_data["x"]
        )

    @staticmethod
    def reconstruct_path(
        came_from: dict[int, int],
        destination: int
    ) -> list[int]:
        """
        Reconstruct the shortest path by following
        predecessor pointers backward.
        """

        path = [destination]
        current = destination

        while current in came_from:
            current = came_from[current]
            path.append(current)

        path.reverse()

        return path

    def get_edge_weight(
            self,
            source: int,
            destination: int
    ) -> float:
        """
        Return minimum edge length between two nodes.

        Supports Graph, DiGraph, MultiGraph,
        and MultiDiGraph.

        Raises ValueError for missing or invalid weights.
        """
        edge_data = self.graph.get_edge_data(
            source,
            destination
        )

        if edge_data is None:
            raise ValueError(
                f"No edge between {source} and {destination}"
            )

        if self.graph.is_multigraph():
            edge_weights = [data.get(self.weight) for data in edge_data.values()]
        else:
            edge_weights = [edge_data.get(self.weight)]

        weights = []

        for value in edge_weights:
            if (
                    value is None
                    or isinstance(value, bool)
            ):
                raise ValueError(
                    f"Invalid edge weight '{self.weight}': {value}"
                )

            try:
                weight = float(value)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid edge weight '{self.weight}': {value}"
                ) from exc

            if not math.isfinite(weight) or weight < 0:
                raise ValueError(
                    f"A* requires finite, nonnegative '{self.weight}' weights."
                )

            weights.append(weight)

        return min(weights)

    def find_shortest_path(
        self,
        source: int,
        destination: int
    ) -> PathResult:
        """
        Find shortest path using the A* algorithm.

        f(n) = g(n) + h(n)

        g(n): shortest known distance from source to n
        h(n): estimated distance from n to destination

        Returns:
            PathResult containing path, distance,
            execution time, and nodes explored.
        """

        start_time = time.perf_counter()

        result = PathResult(
            algorithm="AStar",
            source=source,
            destination=destination
        )

        if source not in self.graph:
            raise nx.NodeNotFound(
                f"Source node {source} not found in graph."
            )

        if destination not in self.graph:
            raise nx.NodeNotFound(
                f"Destination node {destination} not found in graph."
            )

        if source == destination:
            result.path = [source]
            result.total_distance = 0.0
            result.path_found = True
            result.nodes_explored = 1
            result.execution_time_ms = (
                time.perf_counter() - start_time
            ) * 1000
            return result

        # Priority queue entries:
        # (estimated_total_cost, actual_cost, node)
        open_set = []

        # Shortest known cost from source to each node.
        g_score = {source: 0.0}

        # Track predecessors for path reconstruction.
        came_from = {}

        # Nodes whose outgoing edges have been explored.
        explored = set()

        # Initial estimated total cost.
        initial_f = self.heuristic(
            source,
            destination
        )

        heapq.heappush(
            open_set,
            (initial_f, 0.0, source)
        )

        while open_set:

            # Select node with lowest estimated total cost.
            current_f, current_g, current = (
                heapq.heappop(open_set)
            )

            # Ignore outdated queue entries.
            if current_g > g_score.get(
                current,
                float("inf")
            ):
                continue

            # Skip nodes already expanded at this cost.
            if current in explored:
                continue

            explored.add(current)

            # Destination reached.
            if current == destination:

                result.path = self.reconstruct_path(
                    came_from,
                    destination
                )

                result.total_distance = g_score[
                    destination
                ]

                result.path_found = True
                break

            # Explore neighboring nodes.
            for neighbor in self.graph.neighbors(current):

                edge_weight = self.get_edge_weight(
                    current,
                    neighbor
                )

                tentative_g = (
                    g_score[current] + edge_weight
                )

                # Only update when a better path is found.
                if tentative_g < g_score.get(
                    neighbor,
                    float("inf")
                ):

                    came_from[neighbor] = current

                    g_score[neighbor] = tentative_g

                    h_score = self.heuristic(
                        neighbor,
                        destination
                    )

                    f_score = tentative_g + h_score

                    # Permit reopening if a better route
                    # is found after previous expansion.
                    explored.discard(neighbor)

                    heapq.heappush(
                        open_set,
                        (f_score, tentative_g, neighbor)
                    )

        result.nodes_explored = len(explored)

        result.execution_time_ms = (
            time.perf_counter() - start_time
        ) * 1000

        return result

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
    """Edge-pass Bellman-Ford for finite, nonnegative road weights.

    Graph, DiGraph, MultiGraph and MultiDiGraph inputs are supported. Each
    parallel edge is considered, and directed adjacency preserves one-way roads.
    No edge-list copy is made: auxiliary storage is O(n). Distances are computed
    from the source to all reachable nodes before reconstructing one target path.
    """

    def __init__(self, graph: nx.Graph, weight: str = "length"):
        super().__init__(graph)
        self.weight = weight

    def find_shortest_path(self, source: int, destination: int) -> PathResult:
        started = perf_counter()
        graph = self.graph
        for node in (source, destination):
            if node not in graph:
                raise nx.NodeNotFound(f"Node {node!r} is not in the graph")

        # Do not silently use NetworkX's default weight of 1 for missing costs.
        for u, v, data in graph.edges(data=True):
            try:
                length = float(data[self.weight])
            except (KeyError, TypeError, ValueError, OverflowError) as exc:
                raise ValueError(
                    f"Road {u!r} -> {v!r} needs a numeric '{self.weight}' weight"
                ) from exc
            if (
                isinstance(data[self.weight], bool)
                or not math.isfinite(length)
                or length < 0
            ):
                raise ValueError(
                f"Road {u!r} -> {v!r} needs a finite nonnegative '{self.weight}' weight"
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
                            candidate = distances[u] + float(road[self.weight])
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

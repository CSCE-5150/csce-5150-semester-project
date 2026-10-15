from abc import ABC, abstractmethod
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

    def find_shortest_path(self, source: int, destination: int) -> PathResult:
        raise NotImplementedError


class BellmanFord(PathfindingAlgorithm):

    def find_shortest_path(self,
                          source: int,
                          destination: int) -> PathResult:
        raise NotImplementedError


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

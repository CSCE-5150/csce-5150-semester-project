from dataclasses import dataclass, field

@dataclass
class PathResult:
    algorithm: str
    source: int
    destination: int
    path: list[int] = field(default_factory=list)
    total_distance: float = float("inf")
    execution_time_ms: float = 0.0
    nodes_explored: int = 0
    path_found: bool = False


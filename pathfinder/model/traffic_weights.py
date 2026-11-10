"""Build time-specific travel-time edge weights from traffic observations.

The input type is intentionally independent of any particular NYC DOT file
format. A data adapter can convert its rows to :class:`TrafficObservation`
once the upstream data pipeline is available.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
from typing import Hashable, Iterable

import networkx as nx


@dataclass(frozen=True)
class TrafficObservation:
    """A speed, travel-time, or closure observation for a directed road segment.

    Supply either ``speed_kph`` (kilometers per hour) or ``travel_time_s``.
    Supply ``closed=True`` for a closure; a closed observation needs neither
    cost. ``key`` selects one parallel edge in a MultiGraph. If omitted, the
    observation applies to every parallel edge between ``u`` and ``v``.
    """

    u: Hashable
    v: Hashable
    timestamp: datetime | str
    speed_kph: float | None = None
    travel_time_s: float | None = None
    closed: bool = False
    key: Hashable | None = None


def _as_utc(value: datetime | str) -> datetime:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"Invalid traffic timestamp: {value!r}") from exc
    if not isinstance(value, datetime):
        raise ValueError(f"Traffic timestamp must be a datetime or ISO string, got {value!r}")
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _speed_to_travel_time(length: object, speed_kph: object) -> float:
    if isinstance(length, bool):
        raise ValueError(f"Road length must be a finite nonnegative number, got {length!r}")
    try:
        length_m = float(length)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Road length must be a finite nonnegative number, got {length!r}") from exc
    if not math.isfinite(length_m) or length_m < 0:
        raise ValueError(f"Road length must be a finite nonnegative number, got {length!r}")

    if isinstance(speed_kph, bool):
        raise ValueError(f"Traffic speed must be a finite positive number, got {speed_kph!r}")
    try:
        speed = float(speed_kph)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Traffic speed must be a finite positive number, got {speed_kph!r}") from exc
    if not math.isfinite(speed) or speed <= 0:
        raise ValueError(f"Traffic speed must be a finite positive number, got {speed_kph!r}")

    return length_m * 3.6 / speed


def apply_traffic_weights(
    graph: nx.Graph,
    observations: Iterable[TrafficObservation],
    *,
    at: datetime | str,
    default_speed_kph: float,
    weight: str = "travel_time_s",
    max_age: timedelta | None = None,
) -> nx.Graph:
    """Return a graph copy weighted by the latest observations at ``at``.

    Roads without a matching, sufficiently recent observation use
    ``default_speed_kph``. The source graph is never changed. A closure removes
    the affected edge from the returned graph, so all three pathfinders treat
    it as unavailable and can recalculate over remaining roads.

    Naive datetimes and naive ISO timestamps are interpreted as UTC. For an
    undirected graph, an observation matches either edge orientation.
    """
    at_utc = _as_utc(at)
    if max_age is not None and max_age < timedelta(0):
        raise ValueError("max_age must be nonnegative")
    # Validate the fallback speed even when observations cover every edge.
    _speed_to_travel_time(0, default_speed_kph)

    observations_by_pair: dict[
        tuple[Hashable, Hashable], list[tuple[TrafficObservation, datetime, int]]
    ] = {}
    for index, observation in enumerate(observations):
        if not isinstance(observation, TrafficObservation):
            raise TypeError("observations must contain TrafficObservation values")
        if not isinstance(observation.closed, bool):
            raise ValueError("Traffic observation 'closed' must be a boolean")
        observations_by_pair.setdefault((observation.u, observation.v), []).append(
            (observation, _as_utc(observation.timestamp), index)
        )

    result = graph.copy()
    if result.is_multigraph():
        edges = list(result.edges(keys=True, data=True))
    else:
        edges = [(u, v, None, data) for u, v, data in result.edges(data=True)]

    for u, v, key, attrs in edges:
        candidates = []
        matching = observations_by_pair.get((u, v), [])
        if not graph.is_directed():
            matching = matching + observations_by_pair.get((v, u), [])
        for observation, observed_at, index in matching:
            if observed_at > at_utc:
                continue
            if max_age is not None and at_utc - observed_at > max_age:
                continue
            same_direction = observation.u == u and observation.v == v
            reverse_direction = not graph.is_directed() and observation.u == v and observation.v == u
            if not (same_direction or reverse_direction):
                continue
            if graph.is_multigraph() and observation.key not in (None, key):
                continue
            if not graph.is_multigraph() and observation.key is not None:
                continue
            specificity = int(graph.is_multigraph() and observation.key is not None)
            candidates.append((observed_at, specificity, index, observation))

        selected = max(candidates, default=None, key=lambda item: item[:3])
        if selected is not None and selected[3].closed:
            if graph.is_multigraph():
                result.remove_edge(u, v, key)
            else:
                result.remove_edge(u, v)
            continue

        observation = None if selected is None else selected[3]
        if observation is not None and observation.travel_time_s is not None:
            if observation.speed_kph is not None:
                raise ValueError("An observation must provide speed_kph or travel_time_s, not both")
            travel_time = observation.travel_time_s
            if isinstance(travel_time, bool):
                raise ValueError(f"Traffic travel time must be finite and nonnegative, got {travel_time!r}")
            try:
                travel_time = float(travel_time)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(
                    f"Traffic travel time must be finite and nonnegative, got {observation.travel_time_s!r}"
                ) from exc
            if not math.isfinite(travel_time) or travel_time < 0:
                raise ValueError(
                    f"Traffic travel time must be finite and nonnegative, got {observation.travel_time_s!r}"
                )
            attrs[weight] = travel_time
            continue

        speed = default_speed_kph if observation is None else observation.speed_kph
        if speed is None:
            raise ValueError(f"Open traffic observation for road {u!r}->{v!r} has no speed or travel time")
        attrs[weight] = _speed_to_travel_time(attrs.get("length"), speed)

    return result

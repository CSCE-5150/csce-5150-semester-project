import hashlib
import json
import osmnx as ox
from pathlib import Path
import pytest
import networkx as nx

from pathfinder.dao.map import NetworkXGraphDAO
from pathfinder.model.shortest_path import AStar


@pytest.fixture(scope="session")
def dao():
    data_dir = Path("data/canal_street")

    manifest = json.loads(
        (data_dir / "manifest.json").read_text()
    )

    for filename, expected_hash in manifest["files_sha256"].items():
        actual_hash = hashlib.sha256(
            (data_dir / filename).read_bytes()
        ).hexdigest()

        if actual_hash != expected_hash:
            raise ValueError(
                f"Team dataset checksum mismatch: {filename}"
            )

    graph = ox.load_graphml(
        data_dir / "streets.graphml"
    )

    # Match the notebook's coordinate reference system.
    graph.graph["crs"] = "EPSG:4326"

    assert graph.is_directed()
    assert graph.number_of_nodes() == manifest["nodes"]
    assert graph.number_of_edges() == manifest["directed_edges"]
    assert nx.is_strongly_connected(graph)

    return NetworkXGraphDAO(graph=graph)


# Optional expanded New York dataset; Canal Street remains the default shared graph.
@pytest.fixture(scope="session")
def new_york_medium_dao():
    data_dir = Path(__file__).resolve().parents[1] / "data" / "new_york_medium"
    manifest = json.loads((data_dir / "manifest.json").read_text())

    for filename, expected_hash in manifest["files_sha256"].items():
        actual_hash = hashlib.sha256((data_dir / filename).read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError(f"Expanded New York dataset checksum mismatch: {filename}")

    graph = ox.load_graphml(data_dir / "streets.graphml")
    graph.graph["crs"] = "EPSG:4326"

    assert graph.is_directed() and graph.is_multigraph()
    assert graph.number_of_nodes() == manifest["nodes"]
    assert graph.number_of_edges() == manifest["directed_edges"]
    assert len(max(nx.strongly_connected_components(graph), key=len)) == (
        manifest["largest_strong_component_nodes"]
    )

    return NetworkXGraphDAO(graph=graph)


@pytest.fixture(scope="session")
def new_york_medium_graph(new_york_medium_dao) -> nx.Graph:
    return new_york_medium_dao.get_graph()




@pytest.fixture(scope="session")
def graph(dao) -> nx.Graph:
    return dao.get_graph()

@pytest.fixture(scope="session")
def source_destination(graph):
    """
    Select reachable source and destination nodes
    from the original graph without modifying it.
    """
    for source in graph.nodes:
        reachable = nx.single_source_shortest_path_length(
            graph,
            source,
            cutoff=20
        )

        candidates = {
            node: hops
            for node, hops in reachable.items()
            if node != source
        }

        if candidates:
            destination = max(
                candidates,
                key=candidates.get
            )

            return source, destination

    pytest.skip("No reachable source/destination pair found.")

@pytest.fixture
def astar(graph) -> AStar:
    return AStar(graph)
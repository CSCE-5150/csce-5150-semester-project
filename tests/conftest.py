import pytest
import networkx as nx


@pytest.fixture(scope="session")
def dao():
    # Keep offline algorithm tests independent of downloads and mapping packages.
    from pathfinder.dao.map import NetworkXGraphDAO

    return NetworkXGraphDAO(city="canal_street")


@pytest.fixture(scope="session")
def graph(dao) -> nx.Graph:
    return dao.get_graph()

import pytest
import networkx as nx

from pathfinder.dao.map import NetworkXGraphDAO


@pytest.fixture(scope="session")
def dao() -> NetworkXGraphDAO:
    return NetworkXGraphDAO(city="new_york")


@pytest.fixture(scope="session")
def graph(dao: NetworkXGraphDAO) -> nx.Graph:
    return dao.get_graph()
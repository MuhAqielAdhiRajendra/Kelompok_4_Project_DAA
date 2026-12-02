import pytest

from core.edge import Edge
from core.graph import Graph, landmark_nodes, load_default_graph
from core.node import Node


def make_graph(coords, roads):
    """
    coords: {id: (lat, lon)}
    roads : [(a, b, menit)] — jarak diisi 1 km, bobot waktu ditentukan langsung agar kasus uji jelas.
    """
    nodes = [Node(nid, nid, lon, -lat, "intersection", lat, lon) for nid, (lat, lon) in coords.items()]
    edges = [Edge(f"E{i}", a, b, 1.0, minutes, "local") for i, (a, b, minutes) in enumerate(roads)]
    return Graph(nodes, edges)


@pytest.fixture
def city():
    """Graf jalan OSM Surakarta (salinan baru tiap test)."""
    return load_default_graph()


@pytest.fixture
def lm(city):
    """{nama landmark: id persimpangan}."""
    return landmark_nodes(city)


@pytest.fixture
def detour_graph():
    """
    A ke D: jalur langsung A-E-D cuma 2 ruas tapi lambat (100 mnt),
    jalur memutar A-B-C-D 3 ruas tapi cepat (3 mnt).
    """
    coords = {"A": (0.0, 0.0), "B": (0.01, 0.01), "C": (0.01, 0.02), "D": (0.0, 0.03), "E": (-0.01, 0.015)}
    roads = [("A", "B", 1), ("B", "C", 1), ("C", "D", 1), ("A", "E", 50), ("E", "D", 50)]
    return make_graph(coords, roads)

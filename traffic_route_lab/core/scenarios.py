"""Menerapkan skenario lalu lintas dari data/traffic_scenarios.py ke graf."""
from core.traffic import TrafficLevel
from data.traffic_scenarios import SCENARIOS


def scenario_names():
    return list(SCENARIOS)


def apply_scenario(graph, name):
    graph.reset_traffic()
    for a, b, level, closed in SCENARIOS[name]:
        edge = graph.edge_between(a, b, include_closed=True)
        if edge is None:
            raise ValueError(f"Skenario '{name}': tidak ada jalan {a}-{b}")
        edge.traffic_level = TrafficLevel[level]
        edge.closed = closed

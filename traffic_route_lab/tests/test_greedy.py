from algorithms import dijkstra, greedy
from tests.conftest import make_graph


def heuristic_trap():
    """
    S ke G (G di timur). N dekat G secara garis lurus tapi jalannya macet (30 mnt);
    F lebih jauh dari G tapi jalannya cepat.
    """
    coords = {"S": (0.0, 0.0), "N": (0.0, 0.02), "F": (0.02, 0.0), "G": (0.0, 0.03)}
    roads = [("S", "N", 30), ("N", "G", 1), ("S", "F", 1), ("F", "G", 2)]
    return make_graph(coords, roads)


def test_greedy_follows_straight_line_heuristic():
    g = heuristic_trap()
    r = greedy(g, "S", "G")
    assert r.visited_nodes[:2] == ["S", "N"]  # N paling dekat ke tujuan -> diambil duluan
    assert r.path == ["S", "N", "G"]
    assert r.total_travel_time == 31


def test_greedy_is_not_always_optimal():
    g = heuristic_trap()
    assert greedy(g, "S", "G").total_travel_time > dijkstra(g, "S", "G").total_travel_time


def test_greedy_priority_values_are_distances_to_goal(city, lm):
    goal = lm["UNS Kentingan"]
    r = greedy(city, lm["Purwosari"], goal)
    visits = [s for s in r.steps if s.value is not None and s.kind.name == "VISIT_NODE"]
    assert visits
    for s in visits:
        assert abs(s.value - city.heuristic_km(s.node, goal)) < 1e-12


def test_greedy_visits_few_nodes_on_city(city, lm):
    s, g = lm["Purwosari"], lm["UNS Kentingan"]
    assert greedy(city, s, g).visited_count < dijkstra(city, s, g).visited_count

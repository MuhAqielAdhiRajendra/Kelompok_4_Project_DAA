import itertools
import random

from algorithms import backtracking, dijkstra
from tests.conftest import make_graph
from simulation.step_events import StepKind


def k4():
    coords = {"A": (0, 0), "B": (0.01, 0.01), "C": (-0.01, 0.01), "D": (0, 0.02)}
    roads = [("A", "B", 1), ("A", "C", 2), ("A", "D", 10), ("B", "C", 1), ("B", "D", 5), ("C", "D", 1)]
    return make_graph(coords, roads)


def grid(n=3, seed=0):
    rng = random.Random(seed)
    coords = {f"{r}{c}": (-r * 0.01, c * 0.01) for r in range(n) for c in range(n)}
    roads = []
    for r, c in itertools.product(range(n), repeat=2):
        if c + 1 < n:
            roads.append((f"{r}{c}", f"{r}{c + 1}", rng.randint(1, 9)))
        if r + 1 < n:
            roads.append((f"{r}{c}", f"{r + 1}{c}", rng.randint(1, 9)))
    return make_graph(coords, roads)


def test_exhaustive_enumerates_every_simple_path():
    r = backtracking(k4(), "A", "D", prune=False)
    found = [s.path for s in r.steps if s.kind is StepKind.PATH_FOUND]
    # jalur sederhana A->D di K4: AD, ABD, ACD, ABCD, ACBD
    assert sorted(found) == sorted([("A", "D"), ("A", "B", "D"), ("A", "C", "D"),
                                    ("A", "B", "C", "D"), ("A", "C", "B", "D")])
    for path in found:
        assert len(set(path)) == len(path)  # tidak ada persimpangan diulang


def test_every_visit_is_backtracked():
    r = backtracking(k4(), "A", "D", prune=False)
    visits = sum(s.kind is StepKind.VISIT_NODE for s in r.steps)
    backs = sum(s.kind is StepKind.BACKTRACK for s in r.steps)
    assert backs == visits - 1 == r.backtracking_count  # semua node kecuali start dimundurkan


def test_exhaustive_finds_lowest_cost_path():
    r = backtracking(k4(), "A", "D", prune=False)
    assert r.path == ["A", "B", "C", "D"]
    assert r.total_travel_time == 3


def test_exhaustive_matches_dijkstra_on_random_grids():
    for seed in range(5):
        g = grid(3, seed)
        for s, t in itertools.permutations(g.nodes, 2):
            assert abs(backtracking(g, s, t, prune=False).total_travel_time
                       - dijkstra(g, s, t).total_travel_time) < 1e-9


def test_pruning_keeps_optimality_and_reduces_work():
    g = grid(4, seed=3)
    full = backtracking(g, "00", "33", prune=False)
    pruned = backtracking(g, "00", "33", prune=True)
    assert abs(full.total_travel_time - pruned.total_travel_time) < 1e-9
    assert pruned.visited_count < full.visited_count
    assert any(s.kind is StepKind.PRUNE for s in pruned.steps)


def test_pruned_backtracking_is_optimal_on_city(city, lm):
    for a, b in [("Stasiun Solo Balapan", "Keraton Surakarta"), ("Pasar Gede", "Pura Mangkunegaran"),
                 ("Terminal Tirtonadi", "Gading")]:
        s, t = lm[a], lm[b]
        r = backtracking(city, s, t, record_steps=False)
        assert not r.message
        assert abs(r.total_travel_time - dijkstra(city, s, t).total_travel_time) < 1e-9


def test_backtracking_respects_one_way_streets(city):
    one_way = next(e for e in city.edges.values() if city.edge_between(e.target, e.source) is None)
    r = backtracking(city, one_way.target, one_way.source, record_steps=False)
    assert r.success and len(r.path) > 2  # harus memutar, tidak boleh melawan arus
    for (u, v), e in zip(zip(r.path, r.path[1:]), city.path_edges(r.path)):
        assert (e.source, e.target) == (u, v)


def test_call_limit_stops_search_with_message(city, lm):
    r = backtracking(city, lm["Purwosari"], lm["UNS Kentingan"], prune=False, max_calls=500, record_steps=False)
    assert "Dihentikan" in r.message

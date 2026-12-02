import pytest

from algorithms import ALGORITHMS
from algorithms.bidirectional import SIMILAR
from simulation.step_events import StepKind

MODES = ["BFS", "Greedy", "Dijkstra"]
PAIRS = [("Stasiun Solo Balapan", "Keraton Surakarta"), ("Terminal Tirtonadi", "Gading")]


def assert_valid_route(city, path, start, goal):
    assert path[0] == start and path[-1] == goal
    assert len(set(path)) == len(path)  # jalur sederhana
    for (u, v), e in zip(zip(path, path[1:]), city.path_edges(path)):
        assert e is not None and (e.source, e.target) == (u, v)  # searah, termasuk jalan satu arah


@pytest.mark.parametrize("name", MODES)
def test_routes_are_valid_and_distinct(city, lm, name):
    for a, b in PAIRS:
        s, t = lm[a], lm[b]
        r = ALGORITHMS[name](city, s, t, bidirectional=True)
        assert r.success and 1 <= len(r.alternatives) <= 2
        routes = [r.path] + r.alternatives
        for p in routes:
            assert_valid_route(city, p, s, t)
        for i, p in enumerate(routes):
            for q in routes[i + 1:]:
                ep, eq = set(zip(p, p[1:])), set(zip(q, q[1:]))
                assert len(ep & eq) <= SIMILAR * min(len(ep), len(eq))


@pytest.mark.parametrize("name", MODES)
def test_both_ends_emit_and_collide(city, lm, name):
    r = ALGORITHMS[name](city, lm[PAIRS[0][0]], lm[PAIRS[0][1]], bidirectional=True)
    sides = {ev.side for ev in r.steps if ev.kind is StepKind.VISIT_NODE}
    assert sides == {0, 1}  # gelombang dari awal dan dari tujuan
    meets = [ev for ev in r.steps if ev.kind is StepKind.MEET]
    assert len(meets) >= 1 + len(r.alternatives)
    assert [ev.path for ev in r.steps if ev.kind is StepKind.ALT_PATH] == [tuple(p) for p in r.alternatives]


def test_first_collision_is_main_route_for_bfs(city, lm):
    r = ALGORITHMS["BFS"](city, lm[PAIRS[0][0]], lm[PAIRS[0][1]], bidirectional=True)
    first = next(ev for ev in r.steps if ev.kind is StepKind.MEET)
    assert list(first.path) == r.path


def test_bidirectional_dijkstra_main_route_is_optimal(city, lm):
    import random
    rng = random.Random(3)
    pairs = [(lm[a], lm[b]) for a, b in PAIRS] + [tuple(rng.sample(list(city.nodes), 2)) for _ in range(6)]
    for s, t in pairs:
        opt = ALGORITHMS["Dijkstra"](city, s, t, record_steps=False).total_travel_time
        r = ALGORITHMS["Dijkstra"](city, s, t, record_steps=False, bidirectional=True)
        assert abs(r.total_travel_time - opt) < 1e-9
        assert all(city.path_travel_time(p) >= opt - 1e-9 for p in r.alternatives)


@pytest.mark.parametrize("name", MODES)
def test_edge_cases(city, lm, name):
    s, t = lm[PAIRS[0][0]], lm[PAIRS[0][1]]
    same = ALGORITHMS[name](city, s, s, bidirectional=True)
    assert same.success and same.path == [s] and same.alternatives == []
    for e in city.edges.values():
        if t in (e.source, e.target):
            city.set_closed(e.id, True)
    lost = ALGORITHMS[name](city, s, t, bidirectional=True)
    assert not lost.success and lost.path == [] and lost.alternatives == []

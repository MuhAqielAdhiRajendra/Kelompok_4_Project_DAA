import itertools

from algorithms import backtracking, dijkstra
from algorithms.priority_queue import MinHeap


def test_dijkstra_finds_optimal_weighted_path(detour_graph):
    r = dijkstra(detour_graph, "A", "D")
    assert r.path == ["A", "B", "C", "D"]
    assert r.total_travel_time == 3
    assert r.total_distance == 3


def test_dijkstra_matches_exhaustive_oracle():
    from tests.test_backtracking import grid
    g = grid(3, seed=11)
    for s, t in itertools.permutations(g.nodes, 2):
        assert abs(dijkstra(g, s, t).total_travel_time
                   - backtracking(g, s, t, prune=False).total_travel_time) < 1e-9


def test_dijkstra_on_whole_city_is_never_beaten(city, lm):
    import random

    from algorithms import bfs, greedy
    rng = random.Random(7)
    for _ in range(12):  # pasangan acak di seluruh peta (bisa antarkota)
        s, t = rng.sample(list(city.nodes), 2)
        opt = dijkstra(city, s, t, record_steps=False).total_travel_time
        for fn in (bfs, greedy):
            assert fn(city, s, t, record_steps=False).total_travel_time >= opt - 1e-9
    # backtracking hanya pasangan dalam kota: antarkota selalu menyentuh batas 3 juta kunjungan (lambat)
    for a, b in [("Pasar Gede", "Benteng Vastenburg"), ("Alun-Alun Klaten", "Stasiun Klaten")]:
        s, t = lm[a], lm[b]
        opt = dijkstra(city, s, t, record_steps=False).total_travel_time
        assert abs(backtracking(city, s, t, record_steps=False).total_travel_time - opt) < 1e-9


def test_min_heap_orders_items():
    h = MinHeap()
    for p, item in [(5, "e"), (1, "a"), (3, "c"), (1, "a2"), (4, "d")]:
        h.push(p, item)
    assert [h.pop() for _ in range(len(h))] == [(1, "a"), (1, "a2"), (3, "c"), (4, "d"), (5, "e")]

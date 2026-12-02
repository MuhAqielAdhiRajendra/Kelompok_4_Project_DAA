import pytest

from algorithms import ALGORITHMS, run_all
from analytics.benchmark import run_benchmark
from analytics.metrics import conclusions
from core.traffic import TrafficLevel

# pasangan dekat agar test cepat (Backtracking dijalankan juga)
NEAR = ("Pasar Gede", "Balai Kota Surakarta")
MID = ("Stasiun Solo Balapan", "Keraton Surakarta")


@pytest.fixture
def near(lm):
    return lm[NEAR[0]], lm[NEAR[1]]


@pytest.fixture
def mid(lm):
    return lm[MID[0]], lm[MID[1]]


def test_real_map_is_loaded(city):
    assert len(city.nodes) > 1000 and len(city.edges) > 2000
    assert any(e.road_type in ("living_street", "service") for e in city.edges.values())  # gang ikut
    assert any(city.edge_between(e.target, e.source) is None for e in city.edges.values())  # ada jalan satu arah


def test_cities_are_connected(city, lm):
    """Graf gabungan: Solo dan Klaten saling terjangkau."""
    solo = lm["Stasiun Solo Balapan"]
    for far in ("Alun-Alun Klaten", "Stasiun Klaten"):
        assert ALGORITHMS["Dijkstra"](city, solo, lm[far], record_steps=False).success, far


def test_path_geometry_follows_roads(city, mid):
    path = ALGORITHMS["Dijkstra"](city, *mid).path
    geom = city.path_geometry(path)
    assert len(geom) >= len(path)  # lekukan jalan ikut, bukan garis lurus antar persimpangan
    first, last = city.nodes[path[0]], city.nodes[path[-1]]
    assert geom[0] == (first.lat, first.lon)
    assert abs(geom[-1][0] - last.lat) < 1e-6 and abs(geom[-1][1] - last.lon) < 1e-6


def test_result_object_is_standardized(city, near):
    for name, fn in ALGORITHMS.items():
        r = fn(city, *near)
        for field in ("path", "total_distance", "total_travel_time", "visited_nodes", "explored_edges",
                      "execution_time", "success", "steps", "backtracking_count"):
            assert hasattr(r, field), (name, field)
        assert r.execution_time > 0


def test_algorithms_never_beat_dijkstra(city, mid):
    results = run_all(city, *mid)
    opt = results["Dijkstra"].total_travel_time
    assert abs(results["Backtracking"].total_travel_time - opt) < 1e-9
    assert all(r.total_travel_time >= opt - 1e-9 for r in results.values())
    assert conclusions(results, city)


def test_traffic_changes_can_alter_optimal_path(city, mid):
    # UI lalu lintas sedang dinonaktifkan, tetapi model bobotnya tetap berlaku
    before = ALGORITHMS["Dijkstra"](city, *mid)
    for edge in city.path_edges(before.path):
        city.set_traffic(edge.id, TrafficLevel.JAM)
    after = ALGORITHMS["Dijkstra"](city, *mid)
    assert after.path != before.path
    assert after.total_travel_time > before.total_travel_time


def test_closed_roads_are_never_used(city, near):
    path = ALGORITHMS["Dijkstra"](city, *near).path
    closed = city.edge_between(path[1], path[2])
    city.set_closed(closed.id, True)
    for name, r in run_all(city, *near).items():
        assert r.success, name
        for e in city.path_edges(r.path):
            assert e.id != closed.id and not e.closed, name


def test_unreachable_destination_is_handled(city, near):
    start, goal = near
    for e in city.edges.values():
        if goal in (e.source, e.target):
            city.set_closed(e.id, True)
    for name, r in run_all(city, start, goal).items():
        assert not r.success, name
        assert r.path == [] and r.total_travel_time == 0
        assert r.message


def test_start_equals_destination(city, near):
    s = near[0]
    for name, r in run_all(city, s, s).items():
        assert r.success, name
        assert r.path == [s]
        assert r.total_travel_time == 0 and r.total_distance == 0


def test_unknown_node_raises(city, near):
    with pytest.raises(ValueError):
        ALGORITHMS["BFS"](city, near[0], "X99")


def test_run_all_skips_animation_steps(city, near):
    results = run_all(city, *near)
    assert all(not r.steps and r.execution_time > 0 for r in results.values())  # perbandingan tidak memutar animasi
    for name, r in results.items():  # hasil identik dengan run yang merekam langkah
        full = ALGORITHMS[name](city, *near)
        assert (r.path, r.visited_count, r.explored_edges) == (full.path, full.visited_count, full.explored_edges)


def test_benchmark_statistics(city, near):
    progress = []
    stats = run_benchmark(city, *near, runs=10, progress=lambda d, t: progress.append((d, t)))
    assert progress[-1] == (40, 40)
    for s in stats.values():
        assert s.runs == 10
        assert s.min_ms <= s.avg_ms <= s.max_ms
        assert s.std_ms >= 0
        assert s.avg_nodes > 0

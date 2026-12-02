from algorithms import bfs, dijkstra
from simulation.step_events import StepKind


def test_bfs_minimizes_edge_count_not_travel_time(detour_graph):
    r = bfs(detour_graph, "A", "D")
    assert r.success
    assert r.path == ["A", "E", "D"]           # 2 ruas
    assert r.total_travel_time == 100
    assert dijkstra(detour_graph, "A", "D").path == ["A", "B", "C", "D"]  # 3 ruas tapi lebih cepat


def test_bfs_explores_level_by_level(detour_graph):
    r = bfs(detour_graph, "A", "D")
    assert r.visited_nodes[0] == "A"
    assert set(r.visited_nodes[1:3]) == {"B", "E"}  # tetangga langsung dikunjungi lebih dulu


def test_bfs_records_steps_and_final_path(detour_graph):
    r = bfs(detour_graph, "A", "D")
    assert r.steps[-1].kind is StepKind.FINAL_PATH
    assert list(r.steps[-1].path) == r.path
    assert bfs(detour_graph, "A", "D", record_steps=False).steps == []


def test_bfs_on_city_has_fewest_edges(city, lm):
    s, g = lm["Stasiun Solo Balapan"], lm["Keraton Surakarta"]
    r = bfs(city, s, g)
    assert len(r.path) <= len(dijkstra(city, s, g).path)

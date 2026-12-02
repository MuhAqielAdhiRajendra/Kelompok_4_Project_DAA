"""
Pencarian dua arah: gelombang pencarian memancar dari titik awal DAN dari tujuan secara bergantian.
Setiap kali kedua gelombang bersentuhan (tabrakan), terbentuk satu kandidat rute:
    awal -> ... -> titik temu -> ... -> tujuan
Pencarian berlanjut hingga MAX_ROUTES rute yang cukup berbeda terkumpul (rute utama + cadangan).

mode "bfs"      : antrean FIFO per sisi; rute utama = tabrakan pertama.
mode "greedy"   : min-heap jarak garis lurus ke ujung seberang; rute utama = tabrakan pertama.
mode "dijkstra" : min-heap biaya per sisi; berhenti bila min_awal + min_tujuan >= rute terbaik
                  (kriteria standar Dijkstra dua arah) -> rute utama dijamin tercepat.
Sisi tujuan menelusuri ruas MASUK, sehingga jalan satu arah tetap dihormati.
"""
from collections import deque
from time import perf_counter

from algorithms.priority_queue import MinHeap
from algorithms.utils import build_result, make_recorder, validate
from simulation.step_events import StepKind

MAX_ROUTES = 3
SIMILAR = 0.7  # rute dianggap sama bila > 70% ruasnya (dari rute yang lebih pendek) berimpit


def _trace(parent, n):
    out = []
    while n is not None:
        out.append(n)
        n = parent[n]
    return out


class _Side:
    def __init__(self, idx, root, other, mode, graph):
        self.idx, self.root, self.other, self.mode, self.graph = idx, root, other, mode, graph
        self.parent, self.dist, self.done = {root: None}, {root: 0.0}, set()
        self.frontier = deque() if mode == "bfs" else MinHeap()
        self.push(root)

    def key(self, n):
        return self.graph.heuristic_km(n, self.other) if self.mode == "greedy" else self.dist[n]

    def push(self, n):
        if self.mode == "bfs":
            self.frontier.append(n)
        else:
            self.frontier.push(self.key(n), n)

    def pop(self):
        while self.frontier:
            n = self.frontier.popleft() if self.mode == "bfs" else self.frontier.pop()[1]
            if n not in self.done:
                return n
        return None

    def min_key(self):
        return self.frontier.peek_priority() if self.mode == "dijkstra" else 0.0


def bidirectional(graph, start, goal, mode, name, record_steps=True, max_routes=MAX_ROUTES):
    validate(graph, start, goal)
    rec = make_recorder(record_steps)
    t0 = perf_counter()
    if start == goal:
        rec.emit(StepKind.VISIT_NODE, node=start)
        return build_result(name, graph, [start], [start], 0, (perf_counter() - t0) * 1000, rec)

    fwd, bwd = _Side(0, start, goal, mode, graph), _Side(1, goal, start, mode, graph)
    routes = []  # [biaya, path, himpunan ruas]
    visited, explored, turn = [], 0, 0

    def route_through(f_node, b_node):
        """awal..f_node lalu b_node..tujuan (f_node == b_node bila bertemu di satu persimpangan)."""
        head = _trace(fwd.parent, f_node)[::-1]
        tail = _trace(bwd.parent, b_node)
        return head + (tail[1:] if f_node == b_node else tail)

    def offer(path, meet, side):
        if len(set(path)) != len(path):
            return  # gabungan dua pohon membentuk putaran, bukan jalur sederhana
        cost = graph.path_travel_time(path)
        edges = set(zip(path, path[1:]))
        for r in routes:
            if len(edges & r[2]) > SIMILAR * min(len(edges), len(r[2])):
                if mode == "dijkstra" and cost < r[0]:  # varian lebih cepat menggantikan yang mirip
                    r[:] = [cost, path, edges]
                    rec.emit(StepKind.MEET, node=meet, path=tuple(path), value=cost, side=side)
                return
        routes.append([cost, path, edges])
        rec.emit(StepKind.MEET, node=meet, path=tuple(path), value=cost, side=side)

    def finished():
        if len(routes) < max_routes:
            return False
        if mode != "dijkstra":
            return True
        return fwd.min_key() + bwd.min_key() >= min(r[0] for r in routes)

    while not finished():
        if not fwd.frontier and not bwd.frontier:
            break
        if mode == "dijkstra":
            s = fwd if fwd.min_key() <= bwd.min_key() else bwd
        else:
            s = (fwd, bwd)[turn] if (fwd, bwd)[turn].frontier else (bwd, fwd)[turn]
            turn = 1 - turn
        o = bwd if s is fwd else fwd
        node = s.pop()
        if node is None:
            continue
        s.done.add(node)
        visited.append(node)
        rec.emit(StepKind.VISIT_NODE, node=node, value=s.key(node), side=s.idx)
        if node in o.parent:
            offer(route_through(node, node), node, s.idx)
        for nb, e in (graph.neighbors(node) if s is fwd else graph.incoming_neighbors(node)):
            explored += 1
            rec.emit(StepKind.EXPLORE_EDGE, node=nb, edge=e.id, source=node, side=s.idx)
            nd = s.dist[node] + e.current_travel_time
            if nb not in s.parent or (mode == "dijkstra" and nd < s.dist[nb]):
                s.parent[nb], s.dist[nb] = node, nd
                s.push(nb)
            if nb in o.parent:
                offer(route_through(node, nb) if s is fwd else route_through(nb, node), nb, s.idx)

    if mode == "dijkstra":
        routes.sort(key=lambda r: r[0])
    elapsed = (perf_counter() - t0) * 1000
    result = build_result(name, graph, routes[0][1] if routes else [], visited, explored, elapsed, rec)
    result.alternatives = [r[1] for r in routes[1:max_routes]]
    for i, path in enumerate(result.alternatives, 1):
        rec.emit(StepKind.ALT_PATH, path=tuple(path), value=i)
    return result

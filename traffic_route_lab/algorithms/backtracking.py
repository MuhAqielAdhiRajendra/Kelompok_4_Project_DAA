"""
Backtracking: DFS yang menelusuri jalur sederhana (tanpa mengulang persimpangan) satu per satu.
Saat buntu atau jalur selesai, algoritma mundur (backtrack) dan mencoba cabang lain.
Ditulis iteratif dengan stack eksplisit karena jalur di peta asli bisa melewati ratusan persimpangan.

prune=True  (default) -> branch and bound, cabang dipangkas jika:
                          1. waktu sejauh ini + estimasi minimum sisa >= rute terbaik
                             (estimasi = jarak garis lurus x laju tercepat, tidak pernah berlebih), atau
                          2. persimpangan itu sudah pernah dicapai dengan waktu lebih cepat.
                          Kedua aturan tidak membuang rute optimal -> hasil tetap optimal.
                          Rute terbaik awal diambil dari Greedy, lalu terus diperketat.
prune=False             -> exhaustive: mengevaluasi SEMUA jalur sederhana (eksponensial, hanya
                          layak untuk graf kecil); dihentikan bila melebihi max_calls.
Sebelum menelusur, dicek dulu apakah tujuan terjangkau (flood fill) agar kasus buntu langsung gagal.
"""
import math
from time import perf_counter

from app.settings import BACKTRACKING_MAX_CALLS
from algorithms.greedy import greedy
from algorithms.utils import build_result, make_recorder, validate
from simulation.step_events import StepKind


def _reachable_to(graph, goal):
    """Node yang punya jalan menuju goal (telusur mundur, karena ada jalan satu arah)."""
    seen, stack = {goal}, [goal]
    while stack:
        for u, _ in graph.incoming_neighbors(stack.pop()):
            if u not in seen:
                seen.add(u)
                stack.append(u)
    return seen


def backtracking(graph, start, goal, record_steps=True, prune=True, max_calls=BACKTRACKING_MAX_CALLS):
    validate(graph, start, goal)
    rec = make_recorder(record_steps)
    t0 = perf_counter()

    rec.emit(StepKind.VISIT_NODE, node=start, value=0.0)
    if start == goal:
        rec.emit(StepKind.PATH_FOUND, node=goal, path=(start,), value=0.0)
        return build_result("Backtracking", graph, [start], [start], 0, (perf_counter() - t0) * 1000, rec)
    reachable = _reachable_to(graph, goal)
    if start not in reachable:
        return build_result("Backtracking", graph, [], [start], 0, (perf_counter() - t0) * 1000, rec)

    rate = graph.min_minutes_per_km()
    est_cache = {}

    def estimate(n):  # batas bawah sisa waktu (menit)
        if n not in est_cache:
            est_cache[n] = graph.heuristic_km(n, goal) * rate
        return est_cache[n]

    sorted_options = {}  # urutan cabang per persimpangan tidak berubah selama satu pencarian -> hitung sekali

    def options(node):
        opts = sorted_options.get(node)
        if opts is None:
            opts = [(nb, e) for nb, e in graph.neighbors(node) if nb in reachable]
            if prune:  # coba cabang paling menjanjikan dulu agar rute bagus cepat ketemu
                opts.sort(key=lambda o: o[1].current_travel_time + estimate(o[0]))
            sorted_options[node] = opts
        return iter(opts)

    best_cost, best_path = math.inf, []
    if prune:  # batas atas awal dari solusi Greedy -> pemangkasan efektif sejak awal penelusuran
        first = greedy(graph, start, goal, record_steps=False)
        best_cost, best_path = first.total_travel_time, first.path
        rec.emit(StepKind.BEST_PATH, node=goal, path=tuple(first.path), value=best_cost)
    best_at = {start: 0.0}
    path, costs, used_edges = [start], [0.0], [None]
    on_path = {start}
    stack = [options(start)]
    visited = [start]
    explored = backtracks = calls = 0

    while stack:
        if calls > max_calls:
            break
        nxt = next(stack[-1], None)
        if nxt is None:  # semua cabang node ini sudah dicoba -> mundur
            stack.pop()
            if len(path) > 1:
                node, edge_id = path.pop(), used_edges.pop()
                costs.pop()
                on_path.discard(node)
                backtracks += 1
                rec.emit(StepKind.BACKTRACK, node=node, edge=edge_id, source=path[-1])
            continue

        nb, edge = nxt
        node, cost = path[-1], costs[-1]
        explored += 1
        rec.emit(StepKind.EXPLORE_EDGE, node=nb, edge=edge.id, source=node)
        if nb in on_path:
            continue  # jalur sederhana: tidak boleh kembali ke persimpangan yang sudah dilewati
        new_cost = cost + edge.current_travel_time
        if prune:
            if new_cost + estimate(nb) >= best_cost or new_cost >= best_at.get(nb, math.inf):
                rec.emit(StepKind.PRUNE, node=nb, edge=edge.id, source=node, value=new_cost)
                continue
            best_at[nb] = new_cost

        calls += 1
        visited.append(nb)
        rec.emit(StepKind.VISIT_NODE, node=nb, edge=edge.id, source=node, value=new_cost)
        if nb == goal:
            found = path + [goal]
            rec.emit(StepKind.PATH_FOUND, node=goal, path=tuple(found), value=new_cost)
            if new_cost < best_cost:
                best_cost, best_path = new_cost, found
                rec.emit(StepKind.BEST_PATH, node=goal, path=tuple(found), value=new_cost)
            backtracks += 1
            rec.emit(StepKind.BACKTRACK, node=goal, edge=edge.id, source=node)
            continue
        path.append(nb)
        costs.append(new_cost)
        used_edges.append(edge.id)
        on_path.add(nb)
        stack.append(options(nb))

    elapsed = (perf_counter() - t0) * 1000
    message = ""
    if calls > max_calls:
        message = (f"Dihentikan setelah {max_calls:,} kunjungan; rute terbaik sejauh ini "
                   "belum tentu optimal.")
    return build_result("Backtracking", graph, best_path, visited, explored, elapsed, rec,
                        backtracks=backtracks, message=message)

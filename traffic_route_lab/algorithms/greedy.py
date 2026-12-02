"""
Greedy Best-First Search: selalu memperluas node dengan jarak garis lurus terkecil ke tujuan.
Cepat karena langsung "mengarah" ke tujuan, tetapi tidak memperhitungkan waktu tempuh jalan.
"""
from time import perf_counter

from algorithms.priority_queue import MinHeap
from algorithms.bidirectional import bidirectional as bidirectional_search
from algorithms.utils import build_result, make_recorder, reconstruct, validate
from simulation.step_events import StepKind


def greedy(graph, start, goal, record_steps=True, bidirectional=False):
    if bidirectional:  # memancar dari awal & tujuan, hingga 3 rute
        return bidirectional_search(graph, start, goal, "greedy", "Greedy", record_steps)
    validate(graph, start, goal)
    rec = make_recorder(record_steps)
    t0 = perf_counter()

    heap = MinHeap()
    heap.push(graph.heuristic_km(start, goal), start)
    parent = {start: None}
    done = set()
    visited = []
    explored = 0
    while heap:
        h, node = heap.pop()
        if node in done:
            continue
        done.add(node)
        visited.append(node)
        rec.emit(StepKind.VISIT_NODE, node=node, value=h)
        if node == goal:
            break
        for nb, edge in graph.neighbors(node):
            explored += 1
            rec.emit(StepKind.EXPLORE_EDGE, node=nb, edge=edge.id, source=node)
            if nb not in parent:
                parent[nb] = node
                heap.push(graph.heuristic_km(nb, goal), nb)

    elapsed = (perf_counter() - t0) * 1000
    path = reconstruct(parent, goal) if goal in done else []
    return build_result("Greedy", graph, path, visited, explored, elapsed, rec)

"""Dijkstra: rute dengan total waktu tempuh minimum (pembanding / ground truth)."""
import math
from time import perf_counter

from algorithms.priority_queue import MinHeap
from algorithms.bidirectional import bidirectional as bidirectional_search
from algorithms.utils import build_result, make_recorder, reconstruct, validate
from simulation.step_events import StepKind


def dijkstra(graph, start, goal, record_steps=True, bidirectional=False):
    if bidirectional:  # memancar dari awal & tujuan, hingga 3 rute
        return bidirectional_search(graph, start, goal, "dijkstra", "Dijkstra", record_steps)
    validate(graph, start, goal)
    rec = make_recorder(record_steps)
    t0 = perf_counter()

    dist = {start: 0.0}
    parent = {start: None}
    heap = MinHeap()
    heap.push(0.0, start)
    done = set()
    visited = []
    explored = 0
    while heap:
        d, node = heap.pop()
        if node in done:
            continue  # entri lama (sudah ada jarak lebih pendek)
        done.add(node)
        visited.append(node)
        rec.emit(StepKind.VISIT_NODE, node=node, value=d)
        if node == goal:
            break
        for nb, edge in graph.neighbors(node):
            explored += 1
            rec.emit(StepKind.EXPLORE_EDGE, node=nb, edge=edge.id, source=node)
            nd = d + edge.current_travel_time
            if nd < dist.get(nb, math.inf):
                dist[nb] = nd
                parent[nb] = node
                heap.push(nd, nb)

    elapsed = (perf_counter() - t0) * 1000
    path = reconstruct(parent, goal) if goal in done else []
    return build_result("Dijkstra", graph, path, visited, explored, elapsed, rec)

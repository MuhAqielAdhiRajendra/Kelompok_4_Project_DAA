"""Breadth-First Search: rute dengan jumlah ruas jalan paling sedikit (bobot waktu diabaikan)."""
from collections import deque
from time import perf_counter

from algorithms.bidirectional import bidirectional as bidirectional_search
from algorithms.utils import build_result, make_recorder, reconstruct, validate
from simulation.step_events import StepKind


def bfs(graph, start, goal, record_steps=True, bidirectional=False):
    if bidirectional:  # memancar dari awal & tujuan, hingga 3 rute
        return bidirectional_search(graph, start, goal, "bfs", "BFS", record_steps)
    validate(graph, start, goal)
    rec = make_recorder(record_steps)
    t0 = perf_counter()

    queue = deque([start])
    parent = {start: None}
    visited = []
    explored = 0
    while queue:
        node = queue.popleft()
        visited.append(node)
        rec.emit(StepKind.VISIT_NODE, node=node)
        if node == goal:
            break
        for nb, edge in graph.neighbors(node):
            explored += 1
            rec.emit(StepKind.EXPLORE_EDGE, node=nb, edge=edge.id, source=node)
            if nb not in parent:
                parent[nb] = node
                queue.append(nb)

    elapsed = (perf_counter() - t0) * 1000
    path = reconstruct(parent, goal) if goal in parent else []
    return build_result("BFS", graph, path, visited, explored, elapsed, rec)

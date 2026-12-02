"""Benchmark berulang tanpa overhead UI/animasi (record_steps=False)."""
from dataclasses import dataclass


from algorithms import ALGORITHMS, algorithm_options


@dataclass
class BenchmarkStats:
    algorithm: str
    runs: int
    avg_ms: float
    min_ms: float
    max_ms: float
    std_ms: float
    avg_nodes: float
    avg_edges: float
    travel_time: float
    distance: float
    path_nodes: int
    success: bool


def run_benchmark(graph, start, goal, runs, names=None, exhaustive_backtracking=False, bidirectional=False,
                  progress=None):
    import numpy as np  # dimuat saat benchmark dijalankan, bukan saat aplikasi dibuka

    names = list(names or ALGORITHMS)
    total = len(names) * runs
    stats = {}
    for i, name in enumerate(names):
        fn = ALGORITHMS[name]
        opts = algorithm_options(name, exhaustive_backtracking, bidirectional)
        times, nodes, edges = np.empty(runs), np.empty(runs), np.empty(runs)
        for k in range(runs):
            r = fn(graph, start, goal, record_steps=False, **opts)
            times[k], nodes[k], edges[k] = r.execution_time, r.visited_count, r.explored_edges
            if progress:
                progress(i * runs + k + 1, total)
        stats[name] = BenchmarkStats(
            algorithm=name, runs=runs,
            avg_ms=float(times.mean()), min_ms=float(times.min()), max_ms=float(times.max()),
            std_ms=float(times.std(ddof=1)) if runs > 1 else 0.0,
            avg_nodes=float(nodes.mean()), avg_edges=float(edges.mean()),
            travel_time=r.total_travel_time, distance=r.total_distance,
            path_nodes=len(r.path), success=r.success,
        )
    return stats

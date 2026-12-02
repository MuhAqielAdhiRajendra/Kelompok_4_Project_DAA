"""Objek hasil standar dan helper bersama untuk semua algoritma."""
from dataclasses import dataclass, field

from app.settings import MAX_RECORDED_STEPS
from simulation.step_events import StepKind, StepRecorder


@dataclass
class AlgorithmResult:
    algorithm: str
    path: list
    total_distance: float      # km
    total_travel_time: float   # menit
    visited_nodes: list        # urutan node yang dikunjungi
    explored_edges: int        # jumlah pemeriksaan ruas jalan
    execution_time: float      # ms, hanya waktu pencarian (tanpa UI)
    success: bool
    steps: list = field(default_factory=list)
    backtracking_count: int = 0
    message: str = ""
    steps_truncated: bool = False
    alternatives: list = field(default_factory=list)  # rute cadangan (pencarian dua arah)

    @property
    def visited_count(self):
        return len(self.visited_nodes)


def validate(graph, start, goal):
    for n in (start, goal):
        if n not in graph.nodes:
            raise ValueError(f"Node tidak dikenal: {n}")


def make_recorder(record_steps):
    return StepRecorder(enabled=record_steps, limit=MAX_RECORDED_STEPS)


def reconstruct(parent, goal):
    path, n = [], goal
    while n is not None:
        path.append(n)
        n = parent[n]
    return path[::-1]


def build_result(name, graph, path, visited, explored, elapsed_ms, recorder, backtracks=0, message=""):
    success = bool(path)
    if success:
        recorder.emit(StepKind.FINAL_PATH, path=tuple(path), value=graph.path_travel_time(path))
    else:
        recorder.emit(StepKind.FAIL)
        message = message or "Tujuan tidak dapat dijangkau dari titik awal."
    return AlgorithmResult(
        algorithm=name,
        path=list(path),
        total_distance=graph.path_distance(path) if success else 0.0,
        total_travel_time=graph.path_travel_time(path) if success else 0.0,
        visited_nodes=visited,
        explored_edges=explored,
        execution_time=elapsed_ms,
        success=success,
        steps=recorder.steps,
        backtracking_count=backtracks,
        message=message,
        steps_truncated=recorder.truncated,
    )

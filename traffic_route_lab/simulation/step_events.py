"""
Langkah-langkah algoritma sebagai data murni (tanpa Qt).
Algoritma hanya mencatat event; SimulationController yang menerjemahkannya ke tampilan.
"""
from dataclasses import dataclass, field
from enum import Enum


class StepKind(Enum):
    VISIT_NODE = "visit"          # node diambil/dikunjungi
    EXPLORE_EDGE = "explore"      # ruas jalan diperiksa
    PRUNE = "prune"               # cabang dipangkas (backtracking)
    BACKTRACK = "backtrack"       # mundur dari node (backtracking)
    PATH_FOUND = "path_found"     # satu jalur lengkap ke tujuan ditemukan (backtracking)
    BEST_PATH = "best_path"       # jalur terbaik sementara diperbarui (backtracking)
    MEET = "meet"                 # gelombang dari awal & tujuan bertabrakan -> kandidat rute (dua arah)
    FINAL_PATH = "final"          # rute akhir
    ALT_PATH = "alt"              # rute cadangan (dua arah), value = nomor urut
    FAIL = "fail"                 # tujuan tidak terjangkau


@dataclass(frozen=True, slots=True)
class StepEvent:
    kind: StepKind
    node: str | None = None
    edge: str | None = None
    source: str | None = None
    path: tuple = field(default=())
    value: float | None = None  # biaya (menit) / prioritas, jika relevan
    side: int = 0               # 0 = dari titik awal, 1 = dari tujuan (pencarian dua arah)


class StepRecorder:
    """Pencatat langkah. enabled=False -> tanpa overhead untuk pengukuran waktu murni."""

    def __init__(self, enabled=True, limit=None):
        self.enabled = enabled
        self.limit = limit
        self.steps = []
        self.truncated = False

    def emit(self, kind, **kw):
        if not self.enabled:
            return
        if (self.limit is not None and len(self.steps) >= self.limit
                and kind not in (StepKind.FINAL_PATH, StepKind.ALT_PATH, StepKind.MEET)):
            self.truncated = True
            return
        self.steps.append(StepEvent(kind, **kw))


def describe(event, graph):
    """Teks log berbahasa Indonesia untuk satu event."""
    name = lambda n: graph.nodes[n].name if n else "-"
    road = lambda e: (graph.edges[e].name or "jalan tanpa nama") if e else "-"
    k = event.kind
    if k is StepKind.VISIT_NODE:
        extra = f" — prioritas {event.value:.2f}" if event.value is not None else ""
        origin = "[dari tujuan] " if event.side else ""
        return f"{origin}Kunjungi {name(event.node)}{extra}"
    if k is StepKind.EXPLORE_EDGE:
        return f"Periksa {road(event.edge)} → {name(event.node)}"
    if k is StepKind.PRUNE:
        return f"Pangkas cabang lewat {road(event.edge)}: tidak mungkin lebih cepat"
    if k is StepKind.BACKTRACK:
        return f"Mundur dari {name(event.node)}"
    if k is StepKind.PATH_FOUND:
        return f"Jalur lengkap ditemukan: {event.value:.2f} mnt"
    if k is StepKind.BEST_PATH:
        return f"Rute terbaik baru: {event.value:.2f} mnt ({len(event.path)} simpul)"
    if k is StepKind.MEET:
        return f"Tabrakan di {name(event.node)}: rute {event.value:.2f} mnt"
    if k is StepKind.ALT_PATH:
        return f"Rute cadangan {int(event.value)}: {len(event.path)} simpul"
    if k is StepKind.FINAL_PATH:
        return f"Rute akhir: {len(event.path)} simpul"
    if k is StepKind.FAIL:
        return "Tujuan tidak dapat dijangkau"
    return str(k)

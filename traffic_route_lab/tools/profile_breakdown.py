"""Rincian RAM per tahap impor/pembuatan objek dan alokasi terbesar (tracemalloc)."""
import gc, sys, tracemalloc
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import psutil
P = psutil.Process()
def rss():
    gc.collect(); return round(P.memory_info().rss / 2**20, 1)
print("python", rss())
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv); print("PySide6 + QApplication", rss())
import numpy, matplotlib.backends.backend_qtagg  # noqa
print("+ numpy/matplotlib", rss())
tracemalloc.start(1)
from core.graph import load_default_graph, landmark_nodes
g = load_default_graph(); print("+ Graph (Node/Edge)", rss())
from ui.map_view import MapView
m = MapView(g, landmark_nodes(g)); print("+ MapView (scene)", rss())
snap = tracemalloc.take_snapshot()
print("\nalokasi Python terbesar:")
for st in snap.statistics("lineno")[:12]:
    print(f"  {st.size / 2**20:6.1f} MB  {st.count:8d} obj  {st.traceback[0].filename.split('traffic_route_lab')[-1]}:{st.traceback[0].lineno}")

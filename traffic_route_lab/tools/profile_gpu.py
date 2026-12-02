"""Raster (CPU) vs OpenGL (GPU) viewport: langkah animasi tercapai per detik & CPU% (kecepatan maks, 4 detik).
    python tools/profile_gpu.py raster|opengl [screenshot.png]"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import psutil
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtWidgets import QApplication
mode = sys.argv[1]
app = QApplication(sys.argv)
from app.main_window import MainWindow
from app.theme import apply_theme
from algorithms import algorithm_options, run_algorithm
apply_theme(app)
w = MainWindow(); w.resize(1640, 960)
if mode == "opengl":
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    vp = QOpenGLWidget(); fmt = QSurfaceFormat(); fmt.setSamples(4); vp.setFormat(fmt)
    w.map.setViewport(vp)
    from PySide6.QtWidgets import QGraphicsView
    w.map.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
w.show()
def pump(ms):
    loop = QEventLoop(); QTimer.singleShot(ms, loop.quit); loop.exec()
pump(1500)
res = run_algorithm("Dijkstra", w.graph.copy(), w.start, w.goal, **algorithm_options("Dijkstra", False, False))
w.on_visualized(res); w.controller.set_speed(3000)
p = psutil.Process(); p.cpu_percent(None); t = time.perf_counter()
pump(4000)
dt = time.perf_counter() - t
print(f"{mode}: {w.controller.index / dt:.0f} langkah/detik (target 3000), CPU {p.cpu_percent(None):.0f}%, "
      f"RSS {p.memory_info().rss / 2**20:.0f} MB, total {w.controller.total}")
if len(sys.argv) > 2:
    w.controller.skip_to_end(); pump(1500); w.grab().save(sys.argv[2])
app.quit()

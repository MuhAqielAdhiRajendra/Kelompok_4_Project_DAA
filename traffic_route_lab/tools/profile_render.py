"""Biaya render per lapisan peta: waktu repaint penuh viewport (ms, median 5x) dengan lapisan tertentu disembunyikan,
serta prototipe viewport OpenGL (GPU). Jalankan di desktop (butuh jendela nyata)."""
import statistics, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QGraphicsSimpleTextItem
from app.main_window import MainWindow
from app.theme import apply_theme
from algorithms import algorithm_options, run_algorithm
from ui.map_view import LayerItem

app = QApplication(sys.argv); apply_theme(app)
w = MainWindow(); w.resize(1640, 960); w.show()
def pump(ms):
    loop = QEventLoop(); QTimer.singleShot(ms, loop.quit); loop.exec()
def frame():
    vp = w.map.viewport(); ts = []
    for _ in range(5):
        t = time.perf_counter(); vp.repaint(); app.processEvents(); ts.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(ts), 1)
pump(800)
items = w.map.scene().items()
groups = {
    "label": [i for i in items if isinstance(i, QGraphicsSimpleTextItem) and i.parentItem() is None],
    "jalan (garis tepi+isi)": [i for i in items if isinstance(i, LayerItem) and i.zValue() <= 6],
    "area & sungai": [i for i in items if i.zValue() < 0],
}
out = {"baseline_idle": frame()}
for name, its in groups.items():
    for i in its: i.setVisible(False)
    out[f"tanpa {name}"] = frame()
    for i in its: i.setVisible(True)
w.map._view_changed()
res = run_algorithm("BFS", w.graph.copy(), w.start, w.goal, **algorithm_options("BFS", False, False))
w.on_visualized(res); w.controller.skip_to_end(); pump(1200)
out["setelah eksplorasi BFS"] = frame()
for layer in w.map.layers.values():
    for it in layer.items.values(): it.pens = it.pens[-1:]
out["eksplorasi tanpa glow"] = frame()
try:
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    w.map.setViewport(QOpenGLWidget()); pump(1500)
    out["OpenGL viewport (dengan eksplorasi, tanpa glow)"] = frame()
except Exception as e:
    out["OpenGL viewport"] = f"gagal: {e}"
for k, v in out.items(): print(f"{k:50} {v} ms")
app.quit()

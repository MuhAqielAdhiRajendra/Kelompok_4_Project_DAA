"""
Profiling yang bisa diulang (sebelum/sesudah optimasi).

    python tools/profile_app.py before      -> tools/profile_before.json
    python tools/profile_app.py after       -> tools/profile_after.json

Mengukur RSS proses (psutil), jumlah QGraphicsItem, jumlah & ukuran StepEvent, waktu algoritma
murni (tanpa pencatatan langkah), waktu dengan pencatatan, waktu penerapan langkah ke peta,
waktu render, dan CPU saat animasi. Algoritma dipanggil langsung (tanpa worker) agar deterministik.
"""
import gc
import json
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import psutil  # noqa: E402

PROC = psutil.Process()
START, GOAL = "Stasiun Solo Balapan", "Keraton Surakarta"
NAMES = ["BFS", "Greedy", "Backtracking", "Dijkstra"]


def rss_mb():
    gc.collect()
    return round(PROC.memory_info().rss / 2**20, 1)


def main(tag):
    report = {"rss_mb": {}, "algo_ms": {}, "events": {}, "render": {}, "results": {}}
    rss = report["rss_mb"]
    rss["python_start"] = rss_mb()

    from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer
    from PySide6.QtWidgets import QApplication

    from algorithms import ALGORITHMS, algorithm_options, run_algorithm, run_all
    from analytics.benchmark import run_benchmark
    from app.main_window import MainWindow
    from app.theme import apply_theme

    app = QApplication(sys.argv)
    apply_theme(app)
    t = time.perf_counter()
    w = MainWindow()
    w.resize(1640, 960)
    w.show()
    report["render"]["startup_s"] = round(time.perf_counter() - t, 3)

    def pump(ms=300):
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    pump(800)
    rss["idle_after_open"] = rss_mb()
    t = time.perf_counter()
    w.map.viewport().grab()
    report["render"]["first_full_render_ms"] = round((time.perf_counter() - t) * 1000, 1)
    rss["after_first_render"] = rss_mb()
    report["render"]["scene_items"] = len(w.map.scene().items())

    g, s, goal = w.graph, w.start, w.goal
    bidir = w.sidebar.bidirectional.isChecked()

    # --- algoritma murni vs dengan pencatatan langkah
    for name in NAMES:
        opts = algorithm_options(name, False, bidir)
        fn = ALGORITHMS[name]
        pure = [fn(g, s, goal, record_steps=False, **opts).execution_time for _ in range(5)]
        t = time.perf_counter()
        r = fn(g, s, goal, record_steps=True, **opts)
        rec_ms = (time.perf_counter() - t) * 1000
        report["algo_ms"][name] = {"pure_median": round(statistics.median(pure), 2),
                                   "with_recording": round(rec_ms, 2)}
        report["results"][name] = {"travel_time": round(r.total_travel_time, 6), "hops": len(r.path) - 1,
                                   "visited": r.visited_count, "explored": r.explored_edges,
                                   "alternatives": [round(g.path_travel_time(p), 6) for p in r.alternatives]}
        report["events"][name] = {"count": len(r.steps), "truncated": r.steps_truncated}
        del r
        gc.collect()

    # --- visualisasi tiap algoritma seperti di UI (run_algorithm -> load -> skip ke akhir)
    for name in NAMES:
        result = run_algorithm(name, g.copy(), s, goal, **algorithm_options(name, False, bidir))
        rss[f"after_search_{name}"] = rss_mb()
        w.on_visualized(result)
        w.controller.pause()
        t = time.perf_counter()
        w.controller.skip_to_end()
        report["render"][f"apply_all_events_{name}_ms"] = round((time.perf_counter() - t) * 1000, 1)
        t = time.perf_counter()
        w.map.viewport().grab()
        report["render"][f"render_after_{name}_ms"] = round((time.perf_counter() - t) * 1000, 1)
        report["render"][f"scene_items_after_{name}"] = len(w.map.scene().items())
        rss[f"after_visualize_{name}"] = rss_mb()
        del result
        w.invalidate()
        pump(100)
        rss[f"after_reset_{name}"] = rss_mb()

    # --- CPU saat animasi (kecepatan default) selama 3 detik
    result = run_algorithm("Dijkstra", g.copy(), s, goal, **algorithm_options("Dijkstra", False, bidir))
    w.on_visualized(result)
    PROC.cpu_percent(None)
    pump(3000)
    report["render"]["cpu_percent_during_animation"] = PROC.cpu_percent(None)
    report["render"]["animation_steps_in_3s"] = w.controller.index
    del result
    w.invalidate()

    # --- compare all & benchmark
    results = run_all(g.copy(), s, goal, bidirectional=bidir)
    w.on_compared(results)
    rss["after_compare_all"] = rss_mb()
    del results
    w.invalidate()
    run_benchmark(g.copy(), s, goal, 10, bidirectional=bidir)
    rss["after_benchmark_10"] = rss_mb()

    # --- pertumbuhan memori: 5x pencarian + visualisasi + reset
    for i in range(5):
        for name in NAMES:
            res = run_algorithm(name, g.copy(), s, goal, **algorithm_options(name, False, bidir))
            w.on_visualized(res)
            w.controller.skip_to_end()
            del res
            w.invalidate()
        pump(50)
        rss[f"after_5x_round_{i + 1}"] = rss_mb()

    report["meta"] = {"tag": tag, "python": sys.version.split()[0], "bidirectional": bidir,
                      "pair": [START, GOAL], "nodes": len(g.nodes), "edges": len(g.edges)}
    out = ROOT / "tools" / f"profile_{tag}.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    w.close()
    QCoreApplication.quit()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "run")

"""Jendela utama: merangkai UI, data graf, worker algoritma, dan controller simulasi."""
from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QLabel, QMainWindow, QMessageBox, QSplitter, QTabWidget, QVBoxLayout, QWidget

from algorithms import algorithm_options, run_algorithm, run_all
from analytics.benchmark import run_benchmark
from app.settings import ALGORITHM_COLORS, APP_NAME, DEFAULT_GOAL, DEFAULT_START, ROAD_LABELS
from core.graph import landmark_nodes, load_default_graph
# from core.scenarios import apply_scenario  # fitur lalu lintas dinonaktifkan sementara
from simulation.simulation_controller import FINISHED, PLAYING, SimulationController
from simulation.step_events import describe
from simulation.worker import Worker
from ui.comparison_panel import ComparisonPanel
from ui.header import Header
from ui.map_view import MapView
from ui.research_panel import ResearchPanel
from ui.result_panel import ResultPanel
from ui.sidebar import Sidebar
# from ui.traffic_panel import TrafficPanel

BATCH_LOG_LINES = 25
# nilai yang ditampilkan di penanda persimpangan aktif selama animasi
VALUE_FORMATS = {"Dijkstra": "{:.1f} mnt", "Backtracking": "{:.1f} mnt", "Greedy": "{:.2f} km"}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1640, 960)
        self.graph = load_default_graph()
        self.landmarks = landmark_nodes(self.graph)
        self.landmark_names = {nid: name for name, nid in self.landmarks.items()}
        self.start, self.goal = self.landmarks[DEFAULT_START], self.landmarks[DEFAULT_GOAL]
        self.pool = QThreadPool.globalInstance()
        self._workers = set()  # simpan referensi agar worker tidak dibersihkan GC sebelum sinyalnya terkirim
        self.controller = SimulationController(self)
        self.has_comparison = False
        self._generation = 0  # naik setiap rute berubah/dibatalkan; hasil worker generasi lama dibuang
        self._busy = False

        central = QWidget(objectName="central")
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.header = Header()
        layout.addWidget(self.header)

        self.sidebar = Sidebar(self.graph, self.landmarks, self.controller)
        self.map = MapView(self.graph, self.landmarks)
        self.map.initial_nodes = [self.start, self.goal]
        self.result_panel = ResultPanel()
        self.comparison_panel = ComparisonPanel()
        # self.traffic_panel = TrafficPanel(self.graph)
        self.research_panel = ResearchPanel()
        self.tabs = QTabWidget()
        self.tabs.addTab(self.result_panel, "Hasil")
        self.tabs.addTab(self.comparison_panel, "Perbandingan")
        # self.tabs.addTab(self.traffic_panel, "Lalu Lintas")
        self.tabs.addTab(self.research_panel, "Riset")
        self.tabs.setMinimumWidth(380)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.sidebar)
        splitter.addWidget(self.map)
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([300, 1000, 400])
        layout.addWidget(splitter, 1)
        self.setCentralWidget(central)
        self.statusBar().showMessage(f"{len(self.graph.nodes):,} persimpangan, {len(self.graph.edges):,} ruas jalan "
                                     "berarah (OSM). Scroll = zoom, seret = geser, klik kanan = pilih awal/tujuan.")

        self.statusBar().addPermanentWidget(QLabel("Data jalan © OpenStreetMap contributors (ODbL)  "))
        self._connect()
        self.sidebar.set_endpoints(self.start, self.goal)
        self.map.set_endpoints(self.start, self.goal, self.landmark_names)

    # ------------------------------------------------------------ wiring
    def _connect(self):
        sb, mv = self.sidebar, self.map
        sb.start_changed.connect(self.set_start)
        sb.goal_changed.connect(self.set_goal)
        sb.visualize_requested.connect(self.visualize)
        sb.compare_requested.connect(self.compare)
        sb.cancel_requested.connect(self.cancel)
        # sb.scenario_requested.connect(self.apply_scenario)
        sb.tiles_toggled.connect(mv.tiles.set_visible)
        sb.tiles_opacity_changed.connect(mv.tiles.set_opacity)
        sb.labels_toggled.connect(mv.set_labels_visible)
        sb.fit_requested.connect(mv.fit)
        sb.focus_requested.connect(lambda: mv.focus_on([self.start, self.goal]))
        mv.tiles.status_changed.connect(lambda msg: self.statusBar().showMessage(msg, 8000))

        mv.edge_clicked.connect(self.on_edge_clicked)
        mv.start_requested.connect(self.set_start)
        mv.goal_requested.connect(self.set_goal)

        # tp = self.traffic_panel
        # tp.traffic_changed.connect(self.on_traffic_changed)
        # tp.closed_changed.connect(self.on_closed_changed)
        # tp.reset_requested.connect(self.on_reset_traffic)
        # tp.start_requested.connect(self.set_start)
        # tp.goal_requested.connect(self.set_goal)

        self.comparison_panel.route_visibility_changed.connect(mv.set_route_visible)
        self.research_panel.benchmark_requested.connect(self.benchmark)

        c = self.controller
        c.step_applied.connect(self.on_step)
        c.batch_applied.connect(self.on_batch)
        c.reset_done.connect(self.on_sim_reset)
        c.state_changed.connect(self.on_sim_state)

        QShortcut(QKeySequence(Qt.Key_Space), self, self.toggle_play)
        QShortcut(QKeySequence(Qt.Key_Right), self, c.step_forward)

    # ------------------------------------------------------------ rute & invalidasi
    def set_start(self, nid):
        self.start = nid
        self._endpoints_changed()

    def set_goal(self, nid):
        self.goal = nid
        self._endpoints_changed()

    def _endpoints_changed(self):
        self.sidebar.set_endpoints(self.start, self.goal)
        self.map.set_endpoints(self.start, self.goal, self.landmark_names)
        self.invalidate()

    def invalidate(self):
        """Hasil lama tidak berlaku lagi (rute berubah). Pencarian yang masih berjalan ikut dibatalkan."""
        self._generation += 1
        if self._busy:
            self._set_busy(False, "Dibatalkan")
        self.controller.load([])
        self.map.clear_overlay()
        if self.has_comparison:
            self.comparison_panel.clear()
            self.has_comparison = False

    # ------------------------------------------------------------ worker
    def _run_worker(self, worker, on_done, status):
        self._workers.add(worker)
        self._set_busy(True, status)
        generation = self._generation

        def finish(handler):
            def slot(payload):
                self._workers.discard(worker)
                if generation != self._generation:
                    return  # hasil usang: rute sudah berubah atau pencarian dibatalkan
                self._set_busy(False, "Siap")
                handler(payload)
            return slot

        worker.signals.finished.connect(finish(on_done))
        worker.signals.failed.connect(finish(self.on_worker_failed))
        self.pool.start(worker)

    def cancel(self):
        """Batalkan pencarian: hasilnya diabaikan. Thread Python tidak bisa dihentikan paksa, jadi perhitungan
        selesai di latar belakang (dibatasi algoritma itu sendiri) lalu dibuang."""
        self._generation += 1
        self._set_busy(False, "Dibatalkan")
        self.statusBar().showMessage("Pencarian dibatalkan.", 4000)

    def _set_busy(self, busy, status):
        self._busy = busy
        self.sidebar.set_busy(busy)
        self.research_panel.set_running(busy)
        self.header.set_status(status)
        self.setCursor(Qt.BusyCursor if busy else Qt.ArrowCursor)

    def on_worker_failed(self, tb):
        QMessageBox.critical(self, "Terjadi kesalahan", tb)

    def _exhaustive(self):
        return self.sidebar.exhaustive.isChecked()

    def _bidirectional(self):
        return self.sidebar.bidirectional.isChecked()

    # ------------------------------------------------------------ aksi utama
    def visualize(self, name):
        opts = algorithm_options(name, self._exhaustive(), self._bidirectional())
        worker = Worker(run_algorithm, name, self.graph.copy(), self.start, self.goal, **opts)
        self._run_worker(worker, self.on_visualized, f"Menjalankan {name}…")

    def on_visualized(self, result):
        self.map.clear_overlay()
        self.map.set_value_format(VALUE_FORMATS.get(result.algorithm))
        self.result_panel.show_result(result, self.graph)
        self.tabs.setCurrentWidget(self.result_panel)
        self.controller.load(result.steps)
        self.controller.play()

    def compare(self):
        worker = Worker(run_all, self.graph.copy(), self.start, self.goal,
                        exhaustive_backtracking=self._exhaustive(), bidirectional=self._bidirectional())
        self._run_worker(worker, self.on_compared, "Membandingkan 4 algoritma…")

    def on_compared(self, results):
        self.controller.load([])
        self.map.show_routes({n: r.path for n, r in results.items()}, ALGORITHM_COLORS)
        self.comparison_panel.show_results(results, self.graph, self.start, self.goal, self.landmark_names)
        self.has_comparison = True
        self.tabs.setCurrentWidget(self.comparison_panel)

    def benchmark(self, runs):
        worker = Worker(run_benchmark, self.graph.copy(), self.start, self.goal, runs,
                        exhaustive_backtracking=self._exhaustive(), bidirectional=self._bidirectional(),
                        with_progress=True)
        generation = self._generation
        worker.signals.progress.connect(
            lambda done, total: generation == self._generation and self.research_panel.set_progress(done, total))
        self._run_worker(worker, self.research_panel.show_stats, f"Benchmark {runs}× …")

    # ------------------------------------------------------------ simulasi
    def toggle_play(self):
        if self.controller.state == PLAYING:
            self.controller.pause()
        else:
            self.controller.play()

    def on_step(self, event, index):
        self.map.apply_event(event)
        text = describe(event, self.graph)
        self.result_panel.log_event(text)
        self.sidebar.sim_controls.update_progress(index, text)

    def on_batch(self, events, index):
        self.map.apply_events(events)
        for ev in events[-BATCH_LOG_LINES:]:
            self.result_panel.log_event(describe(ev, self.graph))
        self.sidebar.sim_controls.update_progress(index, describe(events[-1], self.graph))

    def on_sim_reset(self):
        self.map.clear_overlay()
        self.result_panel.clear_log()
        self.sidebar.sim_controls.update_progress(0, "Siap diputar." if self.controller.total else
                                                  "Belum ada simulasi.")

    def on_sim_state(self, state):
        if state == PLAYING:
            self.header.set_status("Animasi berjalan")
        elif state == FINISHED:
            self.header.set_status("Simulasi selesai")
        elif self.controller.total:
            self.header.set_status("Dijeda")

    # ------------------------------------------------------------ peta
    def on_edge_clicked(self, eid):
        e = self.graph.edges[eid]
        self.statusBar().showMessage(
            f"{e.name or '(tanpa nama)'} — {ROAD_LABELS.get(e.road_type, e.road_type)}, "
            f"{e.distance * 1000:.0f} m, {e.current_travel_time * 60:.0f} detik", 10000)

    # ------------------------------------------------------------ lalu lintas (dinonaktifkan sementara)
    # def _traffic_updated(self, eid=None):
    #     self.map.refresh_edges()
    #     if eid:
    #         self.traffic_panel.show_edge(eid)
    #     self.invalidate()
    #
    # def on_traffic_changed(self, eid, level):
    #     self.graph.set_traffic(eid, level)
    #     self._traffic_updated(eid)
    #
    # def on_closed_changed(self, eid, closed):
    #     self.graph.set_closed(eid, closed)
    #     self._traffic_updated(eid)
    #
    # def on_reset_traffic(self):
    #     self.graph.reset_traffic()
    #     self._traffic_updated(self.traffic_panel.edge_id)
    #
    # def apply_scenario(self, name):
    #     apply_scenario(self.graph, name)
    #     self._traffic_updated(self.traffic_panel.edge_id)

    def closeEvent(self, event):
        self.controller.load([])
        self.pool.clear()
        self.pool.waitForDone(5000)
        super().closeEvent(event)

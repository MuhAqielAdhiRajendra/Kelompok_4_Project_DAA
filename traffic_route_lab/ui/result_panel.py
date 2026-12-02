"""Hasil satu algoritma yang sedang divisualisasikan + log langkah."""
from PySide6.QtWidgets import QFormLayout, QGroupBox, QLabel, QListWidget, QVBoxLayout, QWidget

from app.settings import ALGORITHM_COLORS

MAX_LOG = 400


class ResultPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.title = QLabel("Belum ada algoritma yang dijalankan.")
        self.title.setStyleSheet("font-size: 12pt; font-weight: 700;")
        layout.addWidget(self.title)

        box = QGroupBox("Metrik")
        form = QFormLayout(box)
        self.fields = {}
        for key, label in [("status", "Status"), ("time", "Total waktu tempuh"), ("distance", "Total jarak"),
                           ("hops", "Simpul / ruas di rute"), ("visited", "Node dikunjungi"),
                           ("edges", "Ruas dieksplorasi"), ("exec", "Waktu eksekusi"),
                           ("backtrack", "Jumlah backtrack"), ("steps", "Langkah animasi")]:
            self.fields[key] = QLabel("-")
            form.addRow(label, self.fields[key])
        layout.addWidget(box)

        route_box = QGroupBox("Jalan yang dilalui")
        rv = QVBoxLayout(route_box)
        self.route = QLabel("-")
        self.route.setWordWrap(True)
        rv.addWidget(self.route)
        layout.addWidget(route_box)

        log_box = QGroupBox("Log Langkah")
        lv = QVBoxLayout(log_box)
        self.log = QListWidget()
        self.log.setUniformItemSizes(True)
        lv.addWidget(self.log)
        layout.addWidget(log_box, 1)

    def show_result(self, result, graph):
        color = ALGORITHM_COLORS[result.algorithm]
        self.title.setText(result.algorithm)
        self.title.setStyleSheet(f"font-size: 12pt; font-weight: 700; color: {color};")
        f = self.fields
        f["status"].setText(("Rute ditemukan" if result.success else "Gagal")
                            + (f" — {result.message}" if result.message else ""))
        f["status"].setWordWrap(True)
        f["time"].setText(f"{result.total_travel_time:.2f} menit")
        f["distance"].setText(f"{result.total_distance:.2f} km")
        f["hops"].setText(f"{len(result.path)} simpul / {max(0, len(result.path) - 1)} ruas")
        f["visited"].setText(str(result.visited_count))
        f["edges"].setText(str(result.explored_edges))
        f["exec"].setText(f"{result.execution_time:.4f} ms")
        f["backtrack"].setText(str(result.backtracking_count) if result.algorithm == "Backtracking" else "-")
        f["steps"].setText(f"{len(result.steps):,}" + (" (dipotong)" if result.steps_truncated else ""))
        text = " → ".join(graph.path_streets(result.path)) or "-"
        if result.alternatives:
            lines = [f"<b>Rute 1 (utama):</b> {result.total_travel_time:.2f} mnt · {result.total_distance:.2f} km"]
            for i, alt in enumerate(result.alternatives, 1):
                lines.append(f"<b>Cadangan {i}:</b> {graph.path_travel_time(alt):.2f} mnt · "
                             f"{graph.path_distance(alt):.2f} km")
            text = "<br>".join(lines) + "<br><br>" + text
        self.route.setText(text)
        self.log.clear()

    def log_event(self, text):
        self.log.addItem(text)
        if self.log.count() > MAX_LOG:
            self.log.takeItem(0)
        self.log.scrollToBottom()

    def clear_log(self):
        self.log.clear()

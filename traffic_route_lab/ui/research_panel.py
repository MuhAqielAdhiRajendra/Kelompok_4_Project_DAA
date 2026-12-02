"""Benchmark berulang (10/50/100 run) dengan statistik dan grafik Matplotlib."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                               QProgressBar, QPushButton, QRadioButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from analytics.charts import draw_benchmark
from app.settings import ALGORITHM_COLORS, BENCHMARK_RUNS

COLUMNS = ["Algoritma", "Rata-rata (ms)", "Min (ms)", "Maks (ms)", "Std dev (ms)",
           "Node dikunjungi", "Ruas dieksplorasi", "Waktu tempuh (mnt)"]


class ResearchPanel(QWidget):
    benchmark_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        info = QLabel("Benchmark menjalankan setiap algoritma berulang kali pada rute & lalu lintas saat ini, "
                      "tanpa animasi atau rendering (murni waktu komputasi, time.perf_counter). "
                      "Di peta asli, Backtracking bisa butuh hingga beberapa detik per run untuk rute jauh.")
        info.setWordWrap(True)
        info.setProperty("muted", True)
        layout.addWidget(info)

        row = QHBoxLayout()
        row.addWidget(QLabel("Jumlah run:"))
        self.runs_group = QButtonGroup(self)
        for i, runs in enumerate(BENCHMARK_RUNS):
            rb = QRadioButton(f"{runs}×")
            rb.setChecked(i == 0)
            self.runs_group.addButton(rb, runs)
            row.addWidget(rb)
        row.addStretch(1)
        self.run_btn = QPushButton("Jalankan Benchmark")
        self.run_btn.setProperty("primary", True)
        row.addWidget(self.run_btn)
        layout.addLayout(row)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.setMinimumHeight(140)
        layout.addWidget(self.table)

        self.stats = None
        # matplotlib (±50 MB RAM) baru dimuat saat grafik pertama kali dibutuhkan
        self.figure = self.canvas = None
        self.chart_slot = QVBoxLayout()
        layout.addLayout(self.chart_slot, 1)

        self.save_btn = QPushButton("Simpan Grafik (PNG)")
        self.save_btn.setEnabled(False)
        layout.addWidget(self.save_btn, alignment=Qt.AlignRight)

        self.run_btn.clicked.connect(lambda: self.benchmark_requested.emit(self.runs_group.checkedId()))
        self.save_btn.clicked.connect(self._save)

    def set_running(self, running):
        self.run_btn.setEnabled(not running)
        if running:
            self.progress.setValue(0)

    def set_progress(self, done, total):
        self.progress.setMaximum(total)
        self.progress.setValue(done)

    def show_stats(self, stats):
        self.table.setRowCount(len(stats))
        for row, s in enumerate(stats.values()):
            values = [s.algorithm, f"{s.avg_ms:.4f}", f"{s.min_ms:.4f}", f"{s.max_ms:.4f}", f"{s.std_ms:.4f}",
                      f"{s.avg_nodes:.1f}", f"{s.avg_edges:.1f}",
                      f"{s.travel_time:.2f}" if s.success else "gagal"]
            for col, v in enumerate(values):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignVCenter | (Qt.AlignLeft if col == 0 else Qt.AlignRight))
                if col == 0:
                    item.setForeground(QColor(ALGORITHM_COLORS[s.algorithm]))
                self.table.setItem(row, col, item)
        self.stats = stats
        if self.canvas is None:
            from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
            from matplotlib.figure import Figure
            self.figure = Figure(figsize=(6, 6), dpi=100, layout="constrained", facecolor="#16191c")
            self.canvas = FigureCanvasQTAgg(self.figure)
            self.canvas.setMinimumHeight(380)
            self.chart_slot.addWidget(self.canvas)
        draw_benchmark(self.figure, stats)
        self.canvas.draw_idle()
        self.save_btn.setEnabled(True)

    def _save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Simpan grafik", "benchmark.png", "PNG (*.png)")
        if path:  # versi latar putih untuk makalah
            from matplotlib.figure import Figure
            fig = Figure(figsize=(7, 7), layout="constrained")
            draw_benchmark(fig, self.stats, dark=False)
            fig.savefig(path, dpi=200)

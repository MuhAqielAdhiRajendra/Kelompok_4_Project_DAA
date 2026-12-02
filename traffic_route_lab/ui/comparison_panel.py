"""Tabel perbandingan keempat algoritma + analisis otomatis."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from analytics.metrics import conclusions, gap_percent, is_optimal
from app.settings import ALGORITHM_COLORS, ALGORITHM_ORDER

COLUMNS = ["Algoritma", "Status", "Waktu (mnt)", "Jarak (km)", "Ruas", "Node dikunjungi",
           "Ruas dieksplorasi", "Eksekusi (ms)", "Backtrack", "Selisih vs Dijkstra"]


class ComparisonPanel(QWidget):
    route_visibility_changed = Signal(str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.caption = QLabel("Tekan \"Bandingkan Semua Algoritma\" untuk menjalankan keempat algoritma.")
        self.caption.setWordWrap(True)
        layout.addWidget(self.caption)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.setMinimumHeight(150)
        layout.addWidget(self.table)

        vis = QHBoxLayout()
        vis.addWidget(QLabel("Tampilkan rute:"))
        self.checks = {}
        for name in ALGORITHM_ORDER:
            cb = QCheckBox(name)
            cb.setChecked(True)
            cb.setStyleSheet(f"color: {ALGORITHM_COLORS[name]}; font-weight: 600;")
            cb.toggled.connect(lambda on, n=name: self.route_visibility_changed.emit(n, on))
            self.checks[name] = cb
            vis.addWidget(cb)
        vis.addStretch(1)
        layout.addLayout(vis)

        box = QGroupBox("Analisis")
        bv = QVBoxLayout(box)
        self.analysis = QLabel("-")
        self.analysis.setWordWrap(True)
        self.analysis.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bv.addWidget(self.analysis)
        layout.addWidget(box)
        layout.addStretch(1)

    def show_results(self, results, graph, start, goal, names=None):
        label = lambda n: (names or {}).get(n, graph.nodes[n].name)
        self.caption.setText(f"Rute {label(start)} → {label(goal)}")
        optimal = results["Dijkstra"].total_travel_time
        self.table.setRowCount(len(results))
        for row, (name, r) in enumerate(results.items()):
            ok = is_optimal(r, optimal)
            values = [
                name,
                ("optimal" if ok else "rute ditemukan") if r.success else "gagal",
                f"{r.total_travel_time:.2f}", f"{r.total_distance:.2f}", str(max(0, len(r.path) - 1)),
                str(r.visited_count), str(r.explored_edges), f"{r.execution_time:.4f}",
                str(r.backtracking_count) if name == "Backtracking" else "-",
                f"+{gap_percent(r.total_travel_time, optimal):.1f}%" if r.success else "-",
            ]
            for col, v in enumerate(values):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignVCenter | (Qt.AlignLeft if col < 2 else Qt.AlignRight))
                if col == 0:
                    item.setForeground(QColor(ALGORITHM_COLORS[name]))
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                if ok and col in (1, 2, 9):
                    item.setBackground(QColor("#12301f"))
                self.table.setItem(row, col, item)
        self.analysis.setText("\n".join(f"• {line}" for line in conclusions(results, graph)))
        for cb in self.checks.values():
            cb.blockSignals(True)
            cb.setChecked(True)
            cb.blockSignals(False)

    def clear(self):
        self.table.setRowCount(0)
        self.analysis.setText("-")
        self.caption.setText("Data berubah — jalankan perbandingan lagi.")

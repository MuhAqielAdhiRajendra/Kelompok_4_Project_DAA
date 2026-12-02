"""Info node/jalan yang dipilih di peta + pengeditan lalu lintas dan penutupan jalan."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

from app.settings import ROAD_LABELS, ROAD_SPEEDS
from core.traffic import TrafficLevel


class TrafficPanel(QWidget):
    traffic_changed = Signal(str, object)   # edge_id, TrafficLevel
    closed_changed = Signal(str, bool)
    reset_requested = Signal()
    start_requested = Signal(str)
    goal_requested = Signal(str)

    def __init__(self, graph, parent=None):
        super().__init__(parent)
        self.graph = graph
        self.edge_id = None
        self.node_id = None
        layout = QVBoxLayout(self)

        hint = QLabel("Klik jalan di peta untuk mengubah kepadatan / menutupnya. "
                      "Klik persimpangan untuk melihat detailnya.")
        hint.setWordWrap(True)
        hint.setProperty("muted", True)
        layout.addWidget(hint)

        # --- jalan
        self.edge_box = QGroupBox("Jalan terpilih")
        ef = QFormLayout(self.edge_box)
        self.edge_info = {k: QLabel("-") for k in ("id", "ends", "type", "distance", "base", "current")}
        for key, label in [("id", "ID"), ("ends", "Menghubungkan"), ("type", "Kelas jalan"),
                           ("distance", "Panjang"), ("base", "Waktu dasar"), ("current", "Waktu saat ini")]:
            self.edge_info[key].setWordWrap(True)
            ef.addRow(label, self.edge_info[key])
        self.level = QComboBox()
        for lv in TrafficLevel:
            self.level.addItem(f"{lv.label} (×{lv.multiplier})", lv)
        self.closed = QCheckBox("Jalan ditutup")
        ef.addRow("Kepadatan", self.level)
        ef.addRow("", self.closed)
        layout.addWidget(self.edge_box)

        # --- node
        self.node_box = QGroupBox("Persimpangan terpilih")
        nf = QFormLayout(self.node_box)
        self.node_info = {k: QLabel("-") for k in ("name", "type", "degree", "coord")}
        for key, label in [("name", "Nama"), ("type", "Tipe"), ("degree", "Jumlah jalan"), ("coord", "Koordinat")]:
            nf.addRow(label, self.node_info[key])
        btns = QHBoxLayout()
        self.start_btn = QPushButton("Jadikan awal")
        self.goal_btn = QPushButton("Jadikan tujuan")
        btns.addWidget(self.start_btn)
        btns.addWidget(self.goal_btn)
        nf.addRow(btns)
        layout.addWidget(self.node_box)

        # --- legenda
        legend = QGroupBox("Legenda")
        lv_ = QVBoxLayout(legend)
        for lv in TrafficLevel:
            lv_.addWidget(QLabel(f"<span style='color:{lv.color}'><b>"
                                 f"{lv.label}</b></span> — waktu ×{lv.multiplier}"))
        lv_.addWidget(QLabel("<span style='color:#37474f'><b>Garis putus-putus</b></span> — jalan ditutup"))
        speeds = ", ".join(f"{ROAD_LABELS[k]} {v} km/j" for k, v in ROAD_SPEEDS.items())
        lv_.addWidget(QLabel(f"Kecepatan lancar: {speeds}"))
        lv_.addWidget(QLabel("<span style='color:#00c853'>Awal</span>   "
                             "<span style='color:#d50000'>Tujuan</span>   "
                             "<span style='color:#ffb300'>Landmark</span>   "
                             "<span style='color:#64b5f6'>Bundaran</span>"))
        layout.addWidget(legend)

        reset = QPushButton("Reset semua lalu lintas")
        layout.addWidget(reset)
        layout.addStretch(1)

        self.level.currentIndexChanged.connect(self._level_changed)
        self.closed.toggled.connect(lambda on: self.edge_id and self.closed_changed.emit(self.edge_id, on))
        reset.clicked.connect(self.reset_requested)
        self.start_btn.clicked.connect(lambda: self.node_id and self.start_requested.emit(self.node_id))
        self.goal_btn.clicked.connect(lambda: self.node_id and self.goal_requested.emit(self.node_id))
        self.show_edge(None)
        self.show_node(None)

    def _level_changed(self):
        if self.edge_id:
            self.traffic_changed.emit(self.edge_id, self.level.currentData())

    def show_edge(self, edge_id):
        self.edge_id = None  # cegah sinyal saat mengisi kontrol
        self.edge_box.setEnabled(edge_id is not None)
        if edge_id is None:
            for lbl in self.edge_info.values():
                lbl.setText("-")
            return
        e = self.graph.edges[edge_id]
        nodes = self.graph.nodes
        self.edge_info["id"].setText(e.id)
        self.edge_info["ends"].setText(f"{nodes[e.source].name} ↔ {nodes[e.target].name}")
        self.edge_info["type"].setText(f"{ROAD_LABELS[e.road_type]} ({ROAD_SPEEDS[e.road_type]} km/jam)")
        self.edge_info["distance"].setText(f"{e.distance:.3f} km")
        self.edge_info["base"].setText(f"{e.base_travel_time:.2f} menit")
        self.edge_info["current"].setText(f"{e.current_travel_time:.2f} menit"
                                          + (" — DITUTUP" if e.closed else ""))
        self.level.setCurrentIndex(self.level.findData(e.traffic_level))
        self.closed.setChecked(e.closed)
        self.edge_id = edge_id

    def show_node(self, node_id):
        self.node_id = node_id
        self.node_box.setEnabled(node_id is not None)
        if node_id is None:
            for lbl in self.node_info.values():
                lbl.setText("-")
            return
        n = self.graph.nodes[node_id]
        self.node_info["name"].setText(f"{n.name} ({n.id})")
        self.node_info["type"].setText(n.type)
        self.node_info["degree"].setText(str(len(self.graph.adjacency[node_id])))
        self.node_info["coord"].setText(f"{n.lat:.5f}, {n.lon:.5f}")

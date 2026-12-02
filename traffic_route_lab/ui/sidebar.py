"""Panel kiri: pilih rute, algoritma, tampilan peta, dan kontrol simulasi."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                               QPushButton, QRadioButton, QScrollArea, QSlider, QVBoxLayout, QWidget)

from app.settings import ALGORITHM_COLORS, ALGORITHM_DESCRIPTIONS, ALGORITHM_ORDER, TILE_DEFAULT_OPACITY
# from core.scenarios import scenario_names  # fitur lalu lintas dinonaktifkan sementara
from ui.simulation_controls import SimulationControls

CUSTOM_ROLE = Qt.UserRole + 1  # menandai item "titik dipilih dari peta"


class Sidebar(QScrollArea):
    start_changed = Signal(str)
    goal_changed = Signal(str)
    visualize_requested = Signal(str)
    compare_requested = Signal()
    cancel_requested = Signal()
    # scenario_requested = Signal(str)
    tiles_toggled = Signal(bool)
    tiles_opacity_changed = Signal(float)
    labels_toggled = Signal(bool)
    fit_requested = Signal()
    focus_requested = Signal()

    def __init__(self, graph, landmarks, controller, parent=None):
        super().__init__(parent)
        self.graph = graph
        self.setWidgetResizable(True)
        self.setMinimumWidth(290)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(10, 4, 10, 10)
        self.setWidget(body)

        # --- rute
        route = QGroupBox("Rute")
        form = QFormLayout(route)
        self.start_combo, self.goal_combo = QComboBox(), QComboBox()
        for combo in (self.start_combo, self.goal_combo):
            for name, nid in landmarks.items():
                combo.addItem(name, nid)
        buttons = QHBoxLayout()
        swap = QPushButton("Tukar")
        focus = QPushButton("Lihat rute")
        buttons.addWidget(swap)
        buttons.addWidget(focus)
        form.addRow("Awal", self.start_combo)
        form.addRow("Tujuan", self.goal_combo)
        form.addRow(buttons)
        hint = QLabel("Klik kanan di mana saja pada peta (termasuk gang) untuk menjadikannya awal/tujuan.")
        hint.setWordWrap(True)
        hint.setProperty("muted", True)
        form.addRow(hint)
        layout.addWidget(route)

        # --- algoritma
        algo = QGroupBox("Algoritma")
        av = QVBoxLayout(algo)
        self.algo_group = QButtonGroup(self)
        for i, name in enumerate(ALGORITHM_ORDER):
            rb = QRadioButton(name)
            rb.setStyleSheet(f"QRadioButton {{ color: {ALGORITHM_COLORS[name]}; font-weight: 600; }}")
            rb.setToolTip(ALGORITHM_DESCRIPTIONS[name])
            rb.setChecked(i == 0)
            self.algo_group.addButton(rb, i)
            av.addWidget(rb)
        self.algo_desc = QLabel(ALGORITHM_DESCRIPTIONS[ALGORITHM_ORDER[0]])
        self.algo_desc.setWordWrap(True)
        self.algo_desc.setProperty("muted", True)
        av.addWidget(self.algo_desc)
        self.exhaustive = QCheckBox("Backtracking exhaustive (tanpa pruning)")
        self.exhaustive.setToolTip("Mengevaluasi SEMUA jalur sederhana. Di peta asli hampir pasti berhenti di batas "
                                   "kunjungan maksimum (kompleksitas eksponensial).")
        av.addWidget(self.exhaustive)
        self.bidirectional = QCheckBox("Dua arah (awal dan tujuan), 3 rute")
        self.bidirectional.setChecked(True)
        self.bidirectional.setToolTip("BFS, Greedy, dan Dijkstra memancar dari titik awal dan tujuan sekaligus. "
                                      "Tabrakan pertama = rute 1, lanjut hingga 3 tabrakan untuk rute cadangan. "
                                      "Backtracking tetap satu arah.")
        av.addWidget(self.bidirectional)
        self.visualize_btn = QPushButton("Visualisasikan Algoritma")
        self.visualize_btn.setProperty("primary", True)
        self.compare_btn = QPushButton("Bandingkan Semua Algoritma")
        av.addWidget(self.visualize_btn)
        av.addWidget(self.compare_btn)
        self.cancel_btn = QPushButton("Batalkan pencarian")
        self.cancel_btn.setEnabled(False)
        av.addWidget(self.cancel_btn)
        layout.addWidget(algo)

        # --- simulasi
        self.sim_controls = SimulationControls(controller)
        layout.addWidget(self.sim_controls)

        # --- skenario lalu lintas (dinonaktifkan sementara)
        # scen = QGroupBox("Skenario Lalu Lintas")
        # sh = QHBoxLayout(scen)
        # self.scenario_combo = QComboBox()
        # self.scenario_combo.addItems(scenario_names())
        # apply_btn = QPushButton("Terapkan")
        # sh.addWidget(self.scenario_combo, 1)
        # sh.addWidget(apply_btn)
        # layout.addWidget(scen)
        # apply_btn.clicked.connect(lambda: self.scenario_requested.emit(self.scenario_combo.currentText()))

        # --- peta
        mapbox = QGroupBox("Tampilan Peta")
        mv = QVBoxLayout(mapbox)
        self.labels_check = QCheckBox("Label nama jalan")
        self.labels_check.setChecked(True)
        self.tiles_check = QCheckBox("Petak OSM asli (terang)")
        opacity_row = QHBoxLayout()
        opacity_row.addWidget(QLabel("Opasitas petak"))
        self.opacity = QSlider(Qt.Horizontal)
        self.opacity.setRange(10, 100)
        self.opacity.setValue(int(TILE_DEFAULT_OPACITY * 100))
        opacity_row.addWidget(self.opacity, 1)
        fit_btn = QPushButton("Tampilkan seluruh peta")
        mv.addWidget(self.labels_check)
        mv.addWidget(self.tiles_check)
        mv.addLayout(opacity_row)
        mv.addWidget(fit_btn)
        layout.addWidget(mapbox)
        layout.addStretch(1)

        self.start_combo.currentIndexChanged.connect(lambda: self.start_changed.emit(self.start_combo.currentData()))
        self.goal_combo.currentIndexChanged.connect(lambda: self.goal_changed.emit(self.goal_combo.currentData()))
        swap.clicked.connect(self._swap)
        focus.clicked.connect(self.focus_requested)
        self.algo_group.idToggled.connect(self._algo_toggled)
        self.visualize_btn.clicked.connect(lambda: self.visualize_requested.emit(self.selected_algorithm()))
        self.compare_btn.clicked.connect(self.compare_requested)
        self.cancel_btn.clicked.connect(self.cancel_requested)
        self.tiles_check.toggled.connect(self.tiles_toggled)
        self.labels_check.toggled.connect(self.labels_toggled)
        self.opacity.valueChanged.connect(lambda v: self.tiles_opacity_changed.emit(v / 100))
        fit_btn.clicked.connect(self.fit_requested)

    def _algo_toggled(self, idx, checked):
        if checked:
            self.algo_desc.setText(ALGORITHM_DESCRIPTIONS[ALGORITHM_ORDER[idx]])

    def _swap(self):
        s, g = self.start_combo.currentData(), self.goal_combo.currentData()
        self.set_endpoints(g, s)
        self.start_changed.emit(g)
        self.goal_changed.emit(s)

    def selected_algorithm(self):
        return ALGORITHM_ORDER[self.algo_group.checkedId()]

    def _select(self, combo, nid):
        """Pilih node di combo; titik di luar daftar landmark ditambahkan sebagai item 'Titik dipilih'."""
        for i in range(combo.count()):
            if combo.itemData(i, CUSTOM_ROLE):
                combo.removeItem(i)
                break
        idx = combo.findData(nid)
        if idx < 0:
            combo.insertItem(0, f"Titik dipilih: {self.graph.nodes[nid].name}", nid)
            combo.setItemData(0, True, CUSTOM_ROLE)
            idx = 0
        combo.setCurrentIndex(idx)

    def set_endpoints(self, start, goal):
        """Ubah pilihan combo tanpa memancarkan sinyal (dipanggil dari main window)."""
        for combo, nid in ((self.start_combo, start), (self.goal_combo, goal)):
            combo.blockSignals(True)
            self._select(combo, nid)
            combo.blockSignals(False)

    def set_busy(self, busy):
        self.visualize_btn.setEnabled(not busy)
        self.compare_btn.setEnabled(not busy)
        self.cancel_btn.setEnabled(busy)

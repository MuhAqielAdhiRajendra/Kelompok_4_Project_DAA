"""Tombol play/pause/step/reset dan pengatur kecepatan animasi."""
import math

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QGroupBox, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSlider

from app.settings import SPEED_DEFAULT, SPEED_MAX, SPEED_MIN
from simulation.simulation_controller import FINISHED, IDLE, PAUSED, PLAYING


class SimulationControls(QGroupBox):
    def __init__(self, controller, parent=None):
        super().__init__("Kontrol Simulasi", parent)
        self.controller = controller
        grid = QGridLayout(self)

        self.play_btn = QPushButton("Play")
        self.pause_btn = QPushButton("Pause")
        self.step_btn = QPushButton("Step")
        self.end_btn = QPushButton("Akhir")
        self.reset_btn = QPushButton("Reset")
        self.play_btn.setToolTip("Mulai / lanjutkan animasi")
        self.step_btn.setToolTip("Maju satu langkah")
        self.end_btn.setToolTip("Lompat ke langkah terakhir")
        grid.addWidget(self.play_btn, 0, 0)
        grid.addWidget(self.pause_btn, 0, 1)
        grid.addWidget(self.step_btn, 0, 2)
        grid.addWidget(self.end_btn, 1, 0)
        grid.addWidget(self.reset_btn, 1, 1, 1, 2)

        speed_row = QHBoxLayout()
        speed_row.addWidget(QLabel("Kecepatan"))
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(0, 100)  # skala logaritmik SPEED_MIN..SPEED_MAX
        self.speed.setValue(self._to_slider(SPEED_DEFAULT))
        self.speed_label = QLabel()
        self.speed_label.setMinimumWidth(70)
        speed_row.addWidget(self.speed, 1)
        speed_row.addWidget(self.speed_label)
        grid.addLayout(speed_row, 2, 0, 1, 3)

        self.progress = QProgressBar()
        self.progress.setFormat("%v / %m langkah")
        grid.addWidget(self.progress, 3, 0, 1, 3)
        self.event_label = QLabel("Belum ada simulasi.")
        self.event_label.setWordWrap(True)
        self.event_label.setProperty("muted", True)
        grid.addWidget(self.event_label, 4, 0, 1, 3)

        self.play_btn.clicked.connect(controller.play)
        self.pause_btn.clicked.connect(controller.pause)
        self.step_btn.clicked.connect(controller.step_forward)
        self.end_btn.clicked.connect(controller.skip_to_end)
        self.reset_btn.clicked.connect(controller.reset)
        self.speed.valueChanged.connect(self._speed_changed)
        controller.state_changed.connect(self.set_state)
        self._speed_changed(self.speed.value())
        self.set_state(IDLE)

    @staticmethod
    def _to_slider(speed):
        return round(math.log(speed / SPEED_MIN) / math.log(SPEED_MAX / SPEED_MIN) * 100)

    @staticmethod
    def _from_slider(value):
        return max(SPEED_MIN, round(SPEED_MIN * (SPEED_MAX / SPEED_MIN) ** (value / 100)))

    def _speed_changed(self, value):
        speed = self._from_slider(value)
        self.speed_label.setText(f"{speed} langkah/s")
        self.controller.set_speed(speed)

    def set_state(self, state):
        has_steps = self.controller.total > 0
        self.play_btn.setText("Lanjut" if state == PAUSED else "Play")
        self.play_btn.setEnabled(has_steps and state != PLAYING)
        self.pause_btn.setEnabled(state == PLAYING)
        self.step_btn.setEnabled(has_steps and state != FINISHED)
        self.end_btn.setEnabled(has_steps and state != FINISHED)
        self.reset_btn.setEnabled(has_steps)
        self.progress.setMaximum(max(1, self.controller.total))
        self.progress.setValue(self.controller.index)

    def update_progress(self, index, text):
        self.progress.setValue(index)
        self.event_label.setText(text)

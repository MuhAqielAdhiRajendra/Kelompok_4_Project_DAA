"""
Memutar ulang langkah algoritma (StepEvent) dengan QTimer: play, pause, resume, step, reset, kecepatan.
Controller tidak menyentuh widget; ia hanya memancarkan sinyal yang ditangani MapView & panel.
"""
from PySide6.QtCore import QObject, QTimer, Signal

from app.settings import SPEED_DEFAULT

IDLE, PLAYING, PAUSED, FINISHED = "idle", "playing", "paused", "finished"

FRAME_MS = 16  # ~60 fps; kecepatan tinggi = beberapa langkah per frame


class SimulationController(QObject):
    step_applied = Signal(object, int)    # event, index (1-based)
    batch_applied = Signal(list, int)     # banyak event sekaligus, index terakhir
    state_changed = Signal(str)
    reset_done = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.steps = []
        self.index = 0
        self.state = IDLE
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._per_tick = 1
        self.set_speed(SPEED_DEFAULT)

    @property
    def total(self):
        return len(self.steps)

    def load(self, steps):
        self._timer.stop()
        self.steps = list(steps)
        self.index = 0
        self.reset_done.emit()
        self._set_state(IDLE)

    def set_speed(self, steps_per_second):
        interval = max(FRAME_MS, round(1000 / steps_per_second))
        self._per_tick = max(1, round(steps_per_second * interval / 1000))
        self._timer.setInterval(interval)

    def play(self):
        if not self.steps:
            return
        if self.index >= self.total:
            self.reset()
        self._timer.start()
        self._set_state(PLAYING)

    def pause(self):
        if self.state == PLAYING:
            self._timer.stop()
            self._set_state(PAUSED)

    resume = play

    def step_forward(self):
        self.pause()
        if self.index < self.total:
            self._advance(1)
            if self.state != FINISHED:
                self._set_state(PAUSED)

    def skip_to_end(self):
        self._timer.stop()
        self._advance(self.total - self.index)

    def reset(self):
        self._timer.stop()
        self.index = 0
        self.reset_done.emit()
        self._set_state(IDLE)

    def _tick(self):
        self._advance(self._per_tick)

    def _advance(self, count):
        if count <= 0:
            return
        chunk = self.steps[self.index:self.index + count]
        self.index += len(chunk)
        if len(chunk) == 1:
            self.step_applied.emit(chunk[0], self.index)
        elif chunk:
            self.batch_applied.emit(chunk, self.index)
        if self.index >= self.total:
            self._timer.stop()
            self._set_state(FINISHED)

    def _set_state(self, state):
        self.state = state
        self.state_changed.emit(state)

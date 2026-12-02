"""Menjalankan fungsi berat (algoritma, benchmark) di thread pool agar UI Qt tetap responsif."""
import traceback

from PySide6.QtCore import QObject, QRunnable, Signal


class WorkerSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)
    progress = Signal(int, int)  # selesai, total


class Worker(QRunnable):
    """
    Worker(fn, *args, **kwargs). Jika with_progress=True, fn menerima argumen
    progress=callable(done, total) yang diteruskan sebagai sinyal ke thread UI.
    """

    def __init__(self, fn, *args, with_progress=False, **kwargs):
        super().__init__()
        self.fn, self.args, self.kwargs = fn, args, kwargs
        self.signals = WorkerSignals()
        if with_progress:
            self.kwargs["progress"] = self.signals.progress.emit

    def run(self):
        try:
            result = self.fn(*self.args, **self.kwargs)
        except Exception:  # error dikirim ke UI, bukan membuat thread mati diam-diam
            self.signals.failed.emit(traceback.format_exc())
        else:
            self.signals.finished.emit(result)

"""Transisi visual Qt: denyut node aktif dan penggambaran rute akhir secara bertahap."""
import math

from PySide6.QtCore import QEasingCurve, QObject, QVariantAnimation
from PySide6.QtGui import QPainterPath


def partial_path(points, t):
    """QPainterPath sepanjang fraksi t (0..1) dari polyline points."""
    path = QPainterPath()
    if not points:
        return path
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    remaining = sum(lengths) * t
    path.moveTo(*points[0])
    for (a, b), seg in zip(zip(points, points[1:]), lengths):
        if remaining >= seg:
            path.lineTo(*b)
            remaining -= seg
            continue
        if seg > 0:
            f = remaining / seg
            path.lineTo(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
        break
    return path


class AnimationController(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._animations = set()

    def _keep(self, anim):
        self._animations.add(anim)
        anim.finished.connect(lambda: self._animations.discard(anim))
        anim.start()

    def pulse(self, item, scale=1.7, duration=320):
        anim = QVariantAnimation(self)
        anim.setDuration(duration)
        anim.setKeyValueAt(0.0, 1.0)
        anim.setKeyValueAt(0.5, scale)
        anim.setKeyValueAt(1.0, 1.0)
        anim.valueChanged.connect(item.setScale)
        self._keep(anim)

    def draw_route(self, path_item, points, duration=900):
        """Gambar rute dari awal ke tujuan secara bertahap pada QGraphicsPathItem."""
        anim = QVariantAnimation(self)
        anim.setDuration(duration)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.InOutCubic)
        anim.valueChanged.connect(lambda t: path_item.setPath(partial_path(points, t)))
        self._keep(anim)

    def stop_all(self):
        for anim in list(self._animations):
            anim.stop()
        self._animations.clear()

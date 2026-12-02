"""
Peta jalan Surakarta bergaya navigasi malam (dark map) pada QGraphicsView/QGraphicsScene.

- Koordinat scene = piksel Web Mercator zoom 16 (sama dengan petak OSM).
- Jalan digambar dari geometri OSM asli (QPainterPath), dikelompokkan per sel spasial supaya
  ribuan jalan cukup diwakili beberapa ratus item.
- Eksplorasi algoritma digambar sebagai lapisan biru menyala di atas jalan yang sama persis
  dengan ruas graf (satu ruas graf = satu geometri jalan).
"""
import bisect
import math
from collections import defaultdict

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (QBrush, QColor, QCursor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPixmap,
                           QTransform)
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (QGraphicsEllipseItem, QGraphicsItem, QGraphicsPathItem, QGraphicsScene,
                               QGraphicsSimpleTextItem, QGraphicsView, QLabel, QMenu)

from app.settings import (MAP_STYLE as S, ROAD_LABELS, ROAD_WIDTHS, TILE_CACHE_DIR, TILE_DEFAULT_OPACITY,
                          TILE_MAX_ZOOM, TILE_SIZE, TILE_URL, TILE_USER_AGENT, TILE_ZOOM, road_tier)
from core.graph import latlon_to_world, load_map_background
from simulation.animation_controller import AnimationController, partial_path
from simulation.step_events import StepKind

CELL = 320  # ukuran sel spasial (satuan scene)
LABEL_MIN_SCALE = {"landmark": 0.0, "main": 0.33, "minor": 1.3, "gang": 2.6}
ROUTE_WIDTHS = {"Dijkstra": 9, "Backtracking": 6.5, "BFS": 4.5, "Greedy": 2.5}  # mode perbandingan


def color(hex_color, alpha=255):
    c = QColor(hex_color)
    c.setAlpha(alpha)
    return c


def pen(c, width, cosmetic=True, style=Qt.SolidLine):
    p = QPen(QColor(c), width, style, Qt.RoundCap, Qt.RoundJoin)
    p.setCosmetic(cosmetic)
    return p


def point_along(pts, cum, s):
    """Titik pada polyline di jarak s dari awal (cum = jarak kumulatif tiap titik)."""
    i = max(1, min(bisect.bisect_left(cum, s), len(cum) - 1))
    (ax, ay), (bx, by) = pts[i - 1], pts[i]
    f = (s - cum[i - 1]) / ((cum[i] - cum[i - 1]) or 1)
    return ax + (bx - ax) * f, ay + (by - ay) * f


def add_polyline(path, points):
    path.moveTo(*points[0])
    for p in points[1:]:
        path.lineTo(*p)


class LayerItem(QGraphicsPathItem):
    """Path yang digambar dengan beberapa pena berlapis (mis. garis tepi + isi, atau glow + inti)."""

    def __init__(self, pens, z, margin=60):
        super().__init__()
        self.pens = pens
        self.margin = margin
        self.setZValue(z)
        self.setAcceptedMouseButtons(Qt.NoButton)

    def boundingRect(self):  # pena kosmetik tidak ikut skala -> beri margin agar tidak terpotong saat zoom out
        m = self.margin
        return self.path().controlPointRect().adjusted(-m, -m, m, m)

    def paint(self, painter, option, widget=None):
        painter.setBrush(Qt.NoBrush)
        for p in self.pens:
            painter.setPen(p)
            painter.drawPath(self.path())


class CellLayer:
    """Sekumpulan jalan bergaya sama, digabung per sel spasial; hanya sel yang berubah yang digambar ulang."""

    def __init__(self, scene, roads, pens, z, margin=60):
        self.scene, self.roads, self.pens, self.z, self.margin = scene, roads, pens, z, margin
        self.members = defaultdict(set)
        self.items = {}
        self.dirty = set()
        self.opacity = 1.0

    def add(self, rk):
        cell = self.roads.cell[rk]
        if rk not in self.members[cell]:
            self.members[cell].add(rk)
            self.dirty.add(cell)

    def discard(self, rk):
        cell = self.roads.cell[rk]
        if rk in self.members[cell]:
            self.members[cell].discard(rk)
            self.dirty.add(cell)

    def flush(self):
        for cell in self.dirty:
            path = QPainterPath()
            for rk in self.members[cell]:
                add_polyline(path, self.roads.points[rk])
            item = self.items.get(cell)
            if item is None:
                item = LayerItem(self.pens, self.z, self.margin)
                item.setOpacity(self.opacity)
                self.scene.addItem(item)
                self.items[cell] = item
            item.setPath(path)
        self.dirty.clear()

    def clear(self):
        for item in self.items.values():
            self.scene.removeItem(item)
        self.items.clear()
        self.members.clear()
        self.dirty.clear()

    def set_opacity(self, opacity):
        self.opacity = opacity
        for item in self.items.values():
            item.setOpacity(opacity)


class RoadIndex:
    """Jalan fisik (dua arah berbagi satu jalan) beserta geometri scene, sel, dan tingkatnya."""

    def __init__(self, graph):
        self.points, self.cell, self.tier, self.edge, self.bbox = [], [], [], [], []
        self.of_edge = {}
        seen = {}
        for e in graph.edges.values():
            key = (frozenset((e.source, e.target)), frozenset(e.geometry))
            rk = seen.get(key)
            if rk is None:
                rk = seen[key] = len(self.points)
                pts = [latlon_to_world(lat, lon) for lat, lon in e.geometry]
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                mid = pts[len(pts) // 2]
                self.points.append(pts)
                self.cell.append((int(mid[0] // CELL), int(mid[1] // CELL)))
                self.tier.append(road_tier(e.road_type))
                self.edge.append(e)
                self.bbox.append((min(xs), min(ys), max(xs), max(ys)))
            self.of_edge[e.id] = rk
        self.two_way = {rk: 0 for rk in range(len(self.points))}
        for rk in self.of_edge.values():
            self.two_way[rk] += 1

    def nearest(self, x, y, tolerance):
        best, best_d = None, tolerance
        for rk, (x0, y0, x1, y1) in enumerate(self.bbox):
            if x < x0 - tolerance or x > x1 + tolerance or y < y0 - tolerance or y > y1 + tolerance:
                continue
            pts = self.points[rk]
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                dx, dy = bx - ax, by - ay
                t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
                d = math.hypot(x - ax - t * dx, y - ay - t * dy)
                if d < best_d:
                    best, best_d = rk, d
        return best


class Marker(QGraphicsPathItem):
    """Penanda awal (bulatan hijau) / tujuan (pin merah) dengan label; ukuran tetap di layar."""

    def __init__(self, kind, x, y, text):
        super().__init__()
        path = QPainterPath()
        if kind == "goal":
            path.addEllipse(QPointF(0, -22), 10, 10)
            tip = QPainterPath()
            tip.moveTo(-8.5, -17)
            tip.lineTo(0, 0)
            tip.lineTo(8.5, -17)
            tip.closeSubpath()
            path = path.united(tip)
            label_y = -22
        else:
            path.addEllipse(QPointF(0, 0), 8, 8)
            label_y = 0
        self.setPath(path)
        self.setBrush(QColor(S[kind]))
        self.setPen(QPen(QColor("#ffffff"), 2.5))
        self.setPos(x, y)
        self.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        self.setZValue(60)
        self.setAcceptedMouseButtons(Qt.NoButton)
        if kind == "goal":
            dot = QGraphicsEllipseItem(-3.5, -25.5, 7, 7, self)
            dot.setBrush(QColor("#ffffff"))
            dot.setPen(Qt.NoPen)
        else:
            halo = QGraphicsEllipseItem(-16, -16, 32, 32, self)
            halo.setBrush(color(S["start"], 55))
            halo.setPen(Qt.NoPen)
            halo.setFlag(QGraphicsItem.ItemStacksBehindParent)
        label = QGraphicsSimpleTextItem(text, self)
        font = QFont("Segoe UI", 8)
        font.setBold(True)
        label.setFont(font)
        label.setBrush(QColor("#e8eaed"))
        br = label.boundingRect()
        label.setPos(16, label_y - br.height() / 2)


class CurrentMarker(QGraphicsEllipseItem):
    """Persimpangan yang sedang diproses algoritma (+ nilai biaya/heuristik bila ada)."""

    def __init__(self, ring=S["explore"]):
        super().__init__(-6, -6, 12, 12)
        self.setBrush(QColor("#ffffff"))
        self.setPen(QPen(QColor(ring), 3))
        self.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        self.setZValue(55)
        self.setAcceptedMouseButtons(Qt.NoButton)
        self.label = QGraphicsSimpleTextItem("", self)
        self.label.setFont(QFont("Segoe UI", 8))
        self.label.setBrush(QColor("#cfe3ff"))
        self.label.setPos(10, -18)
        self.hide()


class TileLayer(QObject):
    """
    Petak OpenStreetMap opsional (default mati karena peta digambar sendiri bergaya gelap).
    Zoom 16 untuk seluruh area; zoom 17–18 untuk area yang terlihat saat diperbesar. Di-cache di disk.
    """
    status_changed = Signal(str)

    def __init__(self, scene, rect, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.rect = rect
        self.items = []
        self.loaded = set()
        self.opacity = TILE_DEFAULT_OPACITY
        self.visible = False
        self._warned = False
        self.manager = QNetworkAccessManager(self)

    def load_area(self, rect, zoom):
        TILE_CACHE_DIR.mkdir(exist_ok=True)
        f = 2 ** (zoom - TILE_ZOOM)
        rect = rect.intersected(self.rect)
        for tx in range(int(rect.left() * f // TILE_SIZE), int(rect.right() * f // TILE_SIZE) + 1):
            for ty in range(int(rect.top() * f // TILE_SIZE), int(rect.bottom() * f // TILE_SIZE) + 1):
                if (zoom, tx, ty) not in self.loaded:
                    self.loaded.add((zoom, tx, ty))
                    self._load(zoom, tx, ty)

    def update_detail(self, visible_rect, view_scale):
        if not self.visible or view_scale <= 1.2:
            return
        zoom = min(TILE_MAX_ZOOM, TILE_ZOOM + max(1, round(math.log2(view_scale))))
        for z in range(TILE_ZOOM + 1, zoom + 1):
            self.load_area(visible_rect, z)

    def _load(self, zoom, tx, ty):
        cache = TILE_CACHE_DIR / f"{zoom}_{tx}_{ty}.png"
        if cache.exists():
            self._add(zoom, tx, ty, cache.read_bytes())
            return
        req = QNetworkRequest(QUrl(TILE_URL.format(z=zoom, x=tx, y=ty)))
        req.setRawHeader(b"User-Agent", TILE_USER_AGENT.encode())
        reply = self.manager.get(req)
        reply.finished.connect(lambda r=reply, z=zoom, x=tx, y=ty, c=cache: self._done(r, z, x, y, c))

    def _done(self, reply, zoom, tx, ty, cache):
        if reply.error() == QNetworkReply.NoError:
            data = bytes(reply.readAll())
            cache.write_bytes(data)
            self._add(zoom, tx, ty, data)
        else:
            self.loaded.discard((zoom, tx, ty))
            if not self._warned:
                self._warned = True
                self.status_changed.emit("Petak OSM gagal dimuat (cek koneksi internet).")
        reply.deleteLater()

    def _add(self, zoom, tx, ty, data):
        pix = QPixmap()
        if not pix.loadFromData(data):
            return
        f = 2 ** (zoom - TILE_ZOOM)
        item = self.scene.addPixmap(pix)
        item.setPos(tx * TILE_SIZE / f, ty * TILE_SIZE / f)
        item.setScale(1 / f)
        item.setZValue(-90 + zoom - TILE_ZOOM)
        item.setOpacity(self.opacity)
        item.setVisible(self.visible)
        item.setTransformationMode(Qt.SmoothTransformation)
        item.setAcceptedMouseButtons(Qt.NoButton)
        self.items.append(item)

    def set_visible(self, visible):
        self.visible = visible
        if visible:
            self.load_area(self.rect, TILE_ZOOM)
        for it in self.items:
            it.setVisible(visible)

    def set_opacity(self, opacity):
        self.opacity = opacity
        for it in self.items:
            it.setOpacity(opacity)


class MapView(QGraphicsView):
    edge_clicked = Signal(str)
    start_requested = Signal(str)
    goal_requested = Signal(str)
    background_clicked = Signal()

    def __init__(self, graph, landmarks=None, parent=None):
        super().__init__(parent)
        self.graph = graph
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setCacheMode(QGraphicsView.CacheBackground)
        self.setFrameShape(QGraphicsView.NoFrame)

        self.roads = RoadIndex(graph)
        self.road_state = {}
        self.labels = []          # (item, tingkat, node landmark atau None)
        self.endpoints = set()    # label landmark disembunyikan bila sudah ada penanda awal/tujuan
        self.labels_visible = True
        self.route_items = {}
        self.marker_items = {}
        self.candidate_item = None
        self.selected_item = None
        self.value_format = None  # mis. "{:.1f} mnt" untuk biaya Dijkstra pada penanda node aktif
        self.initial_nodes = None
        self._pan_from = None
        self._pan_moved = False
        self._fitted = False
        self.animation = AnimationController(self)

        self._build_background()
        self._build_roads()
        self._build_labels(landmarks or {})
        self.layers = {
            "explored": CellLayer(self.scene(), self.roads,
                                  [pen(S["explore"], 2.6)], 30),
            "explored_b": CellLayer(self.scene(), self.roads,
                                    [pen(S["explore_b"], 2.6)], 30),
            "backtracked": CellLayer(self.scene(), self.roads, [pen(S["backtrack"], 2.2)], 28),
            "pruned": CellLayer(self.scene(), self.roads,
                                [pen(color(S["prune"], 190), 1.6, style=Qt.DotLine)], 29),
        }
        self.current_markers = [CurrentMarker(), CurrentMarker(S["explore_b"])]  # sisi awal, sisi tujuan
        for m in self.current_markers:
            self.scene().addItem(m)
        self.meet_items = []  # titik & rute tabrakan selama animasi dua arah

        rect = self.map_rect.adjusted(-400, -400, 400, 400)
        self.setSceneRect(rect)
        self.tiles = TileLayer(self.scene(), rect, self)
        self._view_timer = QTimer(self, singleShot=True, interval=200)
        self._view_timer.timeout.connect(self._view_changed)
        # lambda wajib: valueChanged(int) akan terbaca sebagai interval jika langsung ke QTimer.start
        self.horizontalScrollBar().valueChanged.connect(lambda _: self._view_timer.start())
        self.verticalScrollBar().valueChanged.connect(lambda _: self._view_timer.start())

        self.info = QLabel(self.viewport())
        self.info.setStyleSheet("background: rgba(23,26,29,0.94); color: #e8eaed; border: 1px solid #2c3137;"
                                "border-radius: 6px; padding: 6px 9px; font-size: 9pt;")
        self.info.hide()

    # ------------------------------------------------------------ build
    # Peta statis (area, sungai, jalan) tidak berubah selama animasi -> digambar di drawBackground dan
    # di-cache Qt sebagai satu pixmap seukuran viewport (CacheBackground). Animasi hanya menggambar ulang
    # lapisan eksplorasi di atasnya, bukan ribuan jalan.  [profiling: repaint idle 148 ms, ~120 ms dari jalan]
    def _build_background(self):
        areas, lines = load_map_background()
        paths = defaultdict(QPainterPath)
        for kind, ring in areas:
            pts = [QPointF(*latlon_to_world(lat, lon)) for lat, lon in ring]
            paths[kind].addPolygon(pts)
            paths[kind].closeSubpath()
        self.static_layers = []  # (pena atau kuas, [(batas, path), ...]) digambar berurutan
        for kind in ("urban", "green", "water"):
            if kind in paths:
                self.static_layers.append((QBrush(QColor(S[kind])), [(paths[kind].boundingRect(), paths[kind])]))
        river = QPainterPath()
        for _, line in lines:
            add_polyline(river, [latlon_to_world(lat, lon) for lat, lon in line])
        self.static_layers.append((pen(S["river"], 7, cosmetic=False), [(river.boundingRect(), river)]))

    def _build_roads(self):
        """Garis tepi semua jalan dulu, lalu isi per tingkat (gang -> utama) seperti peta navigasi."""
        rects = [QRectF(x0, y0, x1 - x0, y1 - y0) for x0, y0, x1, y1 in self.roads.bbox]
        self.map_rect = rects[0]
        for r in rects[1:]:
            self.map_rect = self.map_rect.united(r)
        casings, bodies = [], []
        for tier, fill in (("gang", S["minor"]), ("minor", S["minor"]), ("main", S["main"])):
            cells = defaultdict(QPainterPath)
            for rk, t in enumerate(self.roads.tier):
                if t == tier:
                    add_polyline(cells[self.roads.cell[rk]], self.roads.points[rk])
            # satu path per sel dipakai bersama oleh garis tepi & isi (sebelumnya dibuat dua kali)
            shared = [(path.boundingRect().adjusted(-10, -10, 10, 10), path) for path in cells.values()]
            w = ROAD_WIDTHS[tier]
            casings.append((pen(S["casing"], w + 1.8, cosmetic=False), shared))
            bodies.append((pen(fill, w, cosmetic=False), shared))
        self.static_layers += casings + bodies

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, QColor(S["background"]))
        for style, parts in self.static_layers:
            if isinstance(style, QBrush):
                painter.setPen(Qt.NoPen)
                painter.setBrush(style)
            else:
                painter.setPen(style)
                painter.setBrush(Qt.NoBrush)
            for bounds, path in parts:
                if bounds.intersects(rect):  # hanya sel yang terlihat
                    painter.drawPath(path)

    def _build_labels(self, landmarks):
        """Label nama jalan mengikuti arah jalan; jalan kecil baru tampil saat diperbesar."""
        font = QFont("Segoe UI", 7)
        metrics = QFontMetricsF(font)
        by_name = defaultdict(list)
        for rk, e in enumerate(self.roads.edge):
            if e.name:
                by_name[e.name].append(rk)
        for name, rks in by_name.items():
            tiers = {self.roads.tier[rk] for rk in rks}
            tier = "main" if "main" in tiers else "minor" if "minor" in tiers else "gang"
            need = metrics.horizontalAdvance(name) / LABEL_MIN_SCALE[tier] * 1.15
            spacing = {"main": 1100, "minor": 500, "gang": 280}[tier]
            placed = []
            for pts in self._chains(rks):
                cum = [0.0]
                for a, b in zip(pts, pts[1:]):
                    cum.append(cum[-1] + math.dist(a, b))
                length = cum[-1]
                if length < need:
                    continue
                s = length / 2 if length < spacing else need / 2 + spacing / 3
                while s <= length - need / 2:
                    mid = point_along(pts, cum, s)
                    if not any(math.dist(mid, p) < spacing for p in placed):
                        a, b = point_along(pts, cum, s - need / 2), point_along(pts, cum, s + need / 2)
                        angle = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                        angle = angle - 180 if angle > 90 else angle + 180 if angle < -90 else angle
                        self._add_label(name, mid, angle, font, S["label"], tier)
                        placed.append(mid)
                    s += spacing
        lfont = QFont("Segoe UI", 8)
        lfont.setBold(True)
        for name, nid in landmarks.items():
            n = self.graph.nodes[nid]
            self._add_label(name, (n.x, n.y - 14), 0, lfont, S["landmark"], "landmark", nid)

    def _chains(self, rks):
        """Sambung potongan jalan bernama sama (OSM memotong jalan di tiap persimpangan) jadi polyline panjang."""
        edges, points = self.roads.edge, self.roads.points
        by_node = defaultdict(list)
        for rk in rks:
            by_node[edges[rk].source].append(rk)
            by_node[edges[rk].target].append(rk)
        left = set(rks)
        while left:
            rk = left.pop()
            pts, head, tail = list(points[rk]), edges[rk].source, edges[rk].target
            for at_tail in (True, False):
                end = tail if at_tail else head
                nxt = next((r for r in by_node[end] if r in left), None)
                while nxt is not None:
                    left.discard(nxt)
                    seg = points[nxt] if edges[nxt].source == end else points[nxt][::-1]
                    end = edges[nxt].target if edges[nxt].source == end else edges[nxt].source
                    pts = pts + list(seg[1:]) if at_tail else list(seg[::-1][:-1]) + pts
                    nxt = next((r for r in by_node[end] if r in left), None)
                if at_tail:
                    tail = end
            yield pts

    def _add_label(self, text, pos, angle, font, col, tier, nid=None):
        item = QGraphicsSimpleTextItem(text)
        item.setFont(font)
        item.setBrush(QColor(col))
        br = item.boundingRect()
        item.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        item.setTransform(QTransform().rotate(angle).translate(-br.width() / 2, -br.height() / 2))
        item.setPos(*pos)
        item.setZValue(40 if tier != "landmark" else 45)
        item.setAcceptedMouseButtons(Qt.NoButton)
        self.scene().addItem(item)
        self.labels.append((item, tier, nid))

    # ------------------------------------------------------------ tampilan
    def fit(self):
        self.fitInView(self.map_rect, Qt.KeepAspectRatio)
        self._view_timer.start()

    def focus_on(self, node_ids, margin=300):
        rect = QRectF()
        for nid in node_ids:
            n = self.graph.nodes[nid]
            rect = rect.united(QRectF(n.x - margin, n.y - margin, 2 * margin, 2 * margin))
        self.fitInView(rect, Qt.KeepAspectRatio)
        self._view_timer.start()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._fitted:
            self._fitted = True
            if self.initial_nodes:
                self.focus_on(self.initial_nodes)
            else:
                self.fit()

    def _view_changed(self):
        scale = self.transform().m11()
        for item, tier, nid in self.labels:
            item.setVisible(self.labels_visible and scale >= LABEL_MIN_SCALE[tier] and nid not in self.endpoints)
        self.tiles.update_detail(self.mapToScene(self.viewport().rect()).boundingRect(), scale)

    def set_labels_visible(self, visible):
        self.labels_visible = visible
        self._view_changed()

    # ------------------------------------------------------------ interaksi
    def wheelEvent(self, event):
        factor = 1.2 ** (event.angleDelta().y() / 120)
        scale = self.transform().m11() * factor
        vp, rect = self.viewport().size(), self.sceneRect()
        min_scale = max(vp.width() / rect.width(), vp.height() / rect.height())
        if min_scale <= scale <= 12:
            self.scale(factor, factor)
            self._view_timer.start()

    def nearest_node_at(self, pos):
        p = self.mapToScene(pos)
        return min(self.graph.nodes.values(), key=lambda n: (n.x - p.x()) ** 2 + (n.y - p.y()) ** 2)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._pan_from = event.position()
            self._pan_moved = False
            self.viewport().setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._pan_from is not None:
            delta = event.position() - self._pan_from
            self._pan_from = event.position()
            self._pan_moved = self._pan_moved or abs(delta.x()) + abs(delta.y()) > 1
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - int(delta.x()))
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - int(delta.y()))
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._pan_from is None:
            super().mouseReleaseEvent(event)
            return
        self._pan_from = None
        self.viewport().unsetCursor()
        if self._pan_moved:
            return
        pos = event.position().toPoint()
        p = self.mapToScene(pos)
        rk = self.roads.nearest(p.x(), p.y(), 8 / self.transform().m11())
        if rk is None:
            self.select_road(None)
            self.background_clicked.emit()
            return
        self.select_road(rk, pos)
        self.edge_clicked.emit(self.roads.edge[rk].id)

    def contextMenuEvent(self, event):
        node = self.nearest_node_at(event.pos())
        menu = QMenu(self)
        title = menu.addAction(node.name)
        title.setEnabled(False)
        menu.addSeparator()
        menu.addAction("Jadikan titik awal", lambda: self.start_requested.emit(node.id))
        menu.addAction("Jadikan tujuan", lambda: self.goal_requested.emit(node.id))
        menu.exec(QCursor.pos())

    def select_road(self, rk, pos=None):
        if self.selected_item is not None:
            self.scene().removeItem(self.selected_item)
            self.selected_item = None
        self.info.hide()
        if rk is None:
            return
        item = LayerItem([pen(color(S["select"], 60), 10), pen(S["select"], 3)], 50)
        path = QPainterPath()
        add_polyline(path, self.roads.points[rk])
        item.setPath(path)
        self.scene().addItem(item)
        self.selected_item = item
        e = self.roads.edge[rk]
        one_way = "  ·  satu arah" if self.roads.two_way[rk] == 1 else ""
        self.info.setText(f"<b>{e.name or '(jalan tanpa nama)'}</b><br>"
                          f"{ROAD_LABELS.get(e.road_type, e.road_type)}{one_way}<br>"
                          f"{e.distance * 1000:.0f} m  ·  {e.current_travel_time * 60:.0f} detik tempuh")
        self.info.adjustSize()
        if pos is not None:
            vp = self.viewport()
            self.info.move(min(pos.x() + 14, vp.width() - self.info.width() - 6),
                           min(pos.y() + 14, vp.height() - self.info.height() - 6))
        self.info.show()

    def select_edge(self, edge_id):
        self.select_road(self.roads.of_edge[edge_id] if edge_id else None)

    def set_endpoints(self, start, goal, names=None):
        names = names or {}
        self.endpoints = {start, goal}
        self._view_changed()
        for kind, nid in (("start", start), ("goal", goal)):
            old = self.marker_items.pop(kind, None)
            if old is not None:
                self.scene().removeItem(old)
            if nid is None:
                continue
            node = self.graph.nodes[nid]
            item = Marker(kind, node.x, node.y, names.get(nid, node.name))
            self.scene().addItem(item)
            self.marker_items[kind] = item

    # ------------------------------------------------------------ overlay algoritma
    def set_value_format(self, fmt):
        self.value_format = fmt

    def clear_overlay(self):
        self.animation.stop_all()
        for layer in self.layers.values():
            layer.clear()
            layer.set_opacity(1.0)
        self.road_state.clear()
        for item in self.route_items.values():
            self.scene().removeItem(item)
        self.route_items.clear()
        if self.candidate_item is not None:
            self.scene().removeItem(self.candidate_item)
            self.candidate_item = None
        self._clear_meets()
        for m in self.current_markers:
            m.hide()

    def _clear_meets(self):
        for item in self.meet_items:
            self.scene().removeItem(item)
        self.meet_items.clear()

    def _set_road(self, edge_id, state):
        rk = self.roads.of_edge[edge_id]
        old = self.road_state.get(rk)
        if old == state:
            return
        if old:
            self.layers[old].discard(rk)
        self.layers[state].add(rk)
        self.road_state[rk] = state

    def apply_event(self, event):
        self.apply_events([event], animate=True)

    def apply_events(self, events, animate=False):
        """Terapkan banyak event sekaligus; tiap sel jalan hanya digambar ulang sekali."""
        current, meets, alts = {}, [], []
        best = final = None
        for ev in events:
            k = ev.kind
            explored = "explored_b" if ev.side else "explored"
            if k is StepKind.VISIT_NODE:
                current[ev.side] = (ev.node, ev.value)
                if ev.edge:
                    self._set_road(ev.edge, explored)
            elif k is StepKind.EXPLORE_EDGE:
                self._set_road(ev.edge, explored)
            elif k is StepKind.PRUNE:
                self._set_road(ev.edge, "pruned")
            elif k is StepKind.BACKTRACK:
                self._set_road(ev.edge, "backtracked")
                current[0] = (ev.source, None)
            elif k is StepKind.BEST_PATH:
                best = ev.path
            elif k is StepKind.MEET:
                meets.append(ev)
            elif k is StepKind.FINAL_PATH:
                final = ev.path
            elif k is StepKind.ALT_PATH:
                alts.append(ev)
        for layer in self.layers.values():
            layer.flush()
        for side, (nid, value) in current.items():
            self._move_current(side, nid, value, animate)
        if best is not None:
            self._show_candidate(best)
        for ev in meets:
            self._show_meet(ev, animate)
        if final is not None:
            for m in self.current_markers:
                m.hide()
            self._clear_meets()
            self.show_final(final, animate)
        for ev in alts:
            self._show_alt(ev.path, int(ev.value))

    def _show_meet(self, ev, animate):
        """Titik tabrakan gelombang awal & tujuan + rute kandidatnya (putus-putus)."""
        n = self.graph.nodes[ev.node]
        k = sum(isinstance(i, LayerItem) for i in self.meet_items)  # jumlah rute tabrakan sebelumnya
        route = LayerItem([pen((S["candidate"], S["alt1"], S["alt2"])[k % 3], 3, style=Qt.DashLine)], 45)
        qp = QPainterPath()
        add_polyline(qp, self._route_points(ev.path))
        route.setPath(qp)
        burst = QGraphicsEllipseItem(-7, -7, 14, 14)
        burst.setBrush(QColor(S["meet"]))
        burst.setPen(QPen(QColor("#ffffff"), 2))
        burst.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        burst.setPos(n.x, n.y)
        burst.setZValue(58)
        tag = QGraphicsSimpleTextItem(f"Tabrakan {k + 1} · {ev.value:.1f} mnt", burst)
        tag.setBrush(QColor(S["meet"]))
        tag.setFont(QFont("Segoe UI", 8, QFont.Bold))
        tag.setPos(11, -8 + k * 15)  # tabrakan yang berdekatan tidak saling menimpa labelnya
        for item in (route, burst):
            self.scene().addItem(item)
            self.meet_items.append(item)
        if animate:
            self.animation.pulse(burst, scale=2.4, duration=500)

    def _show_alt(self, path, idx):
        """Rute cadangan: garis berwarna di bawah rute utama + label waktu tempuh."""
        pts = self._route_points(path)
        col = S["alt1"] if idx == 1 else S["alt2"]
        item = LayerItem([pen(color("#000000", 150), 7.5), pen(col, 4.5)], 47 - idx * 0.1)
        qp = QPainterPath()
        add_polyline(qp, pts)
        item.setPath(qp)
        self.scene().addItem(item)
        mid = pts[len(pts) * (1 + idx) // 4]  # cadangan 1 di 50%, cadangan 2 di 75% rute
        tag = QGraphicsSimpleTextItem(f"Cadangan {idx} · {self.graph.path_travel_time(path):.1f} mnt")
        tag.setBrush(QColor(col))
        tag.setFont(QFont("Segoe UI", 8, QFont.Bold))
        tag.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        tag.setPos(*mid)
        tag.setZValue(57)
        self.scene().addItem(tag)
        self.route_items[f"alt{idx}"], self.route_items[f"alt{idx}_tag"] = item, tag

    def _move_current(self, side, nid, value, animate):
        n = self.graph.nodes[nid]
        m = self.current_markers[side]
        m.setPos(n.x, n.y)
        m.label.setText(self.value_format.format(value) if self.value_format and value is not None else "")
        m.show()
        if animate:
            self.animation.pulse(m, scale=1.8, duration=260)

    def _route_points(self, path):
        return [latlon_to_world(lat, lon) for lat, lon in self.graph.path_geometry(path)]

    def _show_candidate(self, path):
        if self.candidate_item is None:
            self.candidate_item = LayerItem([pen(S["candidate"], 3, style=Qt.DashLine)], 45)
            self.scene().addItem(self.candidate_item)
        qp = QPainterPath()
        add_polyline(qp, self._route_points(path))
        self.candidate_item.setPath(qp)

    def show_final(self, path, animate=True):
        if self.candidate_item is not None:
            self.scene().removeItem(self.candidate_item)
            self.candidate_item = None
        for layer in self.layers.values():
            layer.set_opacity(0.45)  # eksplorasi meredup agar rute akhir menonjol
        item = LayerItem([pen(color(S["route"], 70), 16), pen(S["route_casing"], 9), pen(S["route"], 5.5)], 48)
        self.scene().addItem(item)
        self.route_items["final"] = item
        pts = self._route_points(path)
        if animate:
            self.animation.draw_route(item, pts)
        else:
            item.setPath(partial_path(pts, 1.0))

    def show_routes(self, paths, colors):
        """Mode perbandingan: semua rute ditumpuk, yang paling tebal di bawah agar semuanya terlihat."""
        self.clear_overlay()
        order = sorted(paths, key=lambda n: -ROUTE_WIDTHS.get(n, 4))
        for i, name in enumerate(order):
            if not paths[name]:
                continue
            w = ROUTE_WIDTHS.get(name, 4)
            item = LayerItem([pen(color("#000000", 150), w + 3), pen(colors[name], w)], 46 + i)
            qp = QPainterPath()
            add_polyline(qp, self._route_points(paths[name]))
            item.setPath(qp)
            self.scene().addItem(item)
            self.route_items[name] = item

    def set_route_visible(self, name, visible):
        if name in self.route_items:
            self.route_items[name].setVisible(visible)

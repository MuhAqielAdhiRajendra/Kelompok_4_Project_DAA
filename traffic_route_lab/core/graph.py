"""Graf jaringan jalan berbobot (adjacency list) — struktur data yang dipakai semua algoritma."""
import copy
import functools
import gzip
import json
import math

from app.settings import MAP_DATA_FILE, ROAD_SPEEDS, TILE_SIZE, TILE_ZOOM
from core.edge import Edge
from core.node import Node
from core.traffic import TrafficLevel

DEFAULT_SPEED = 20  # km/jam untuk kelas jalan yang tidak dikenal


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def latlon_to_world(lat, lon, zoom=TILE_ZOOM):
    """Lat/lon -> piksel Web Mercator (sistem koordinat petak OSM)."""
    scale = TILE_SIZE * 2 ** zoom
    x = (lon + 180) / 360 * scale
    s = math.sin(math.radians(lat))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * scale
    return x, y


class Graph:
    def __init__(self, nodes, edges):
        self.nodes = {n.id: n for n in nodes}
        self.edges = {}
        self.adjacency = {n.id: [] for n in nodes}
        for e in edges:
            if e.source not in self.nodes or e.target not in self.nodes:
                raise ValueError(f"Edge {e.id} menghubungkan node yang tidak ada: {e.source}-{e.target}")
            if e.id in self.edges:
                raise ValueError(f"ID edge ganda: {e.id}")
            self.edges[e.id] = e
            self.adjacency[e.source].append((e.target, e.id))
            if not e.oneway:
                self.adjacency[e.target].append((e.source, e.id))
        for adj in self.adjacency.values():
            adj.sort()  # urutan tetangga deterministik
        # ruas masuk (untuk telusur mundur), statis: ruas ditutup difilter saat dibaca
        self.incoming = {n: [] for n in self.nodes}
        for u, adj in self.adjacency.items():
            for v, eid in adj:
                self.incoming[v].append((u, eid))

    @classmethod
    def from_osm(cls, data):
        """Graf dari data/solo_map.json.gz. Setiap ruas OSM berarah (jalan dua arah = dua ruas)."""
        nodes = []
        for i, (lat, lon) in enumerate(data["nodes"]):
            x, y = latlon_to_world(lat, lon)
            nodes.append(Node(str(i), "", x, y, "intersection", lat, lon))
        edges, names = [], {n.id: set() for n in nodes}
        for i, (u, v, length_m, highway, name, geom) in enumerate(data["edges"]):
            km = length_m / 1000
            speed = ROAD_SPEEDS.get(highway, DEFAULT_SPEED)
            edges.append(Edge(f"E{i}", str(u), str(v), km, km / speed * 60, highway, name=name,
                              geometry=tuple(map(tuple, geom)), oneway=True))
            if name:
                names[str(u)].add(name)
                names[str(v)].add(name)
        for n in nodes:  # nama persimpangan = nama jalan yang bertemu di sana
            streets = sorted(names[n.id])
            n.name = " / ".join(streets[:2]) if streets else f"Persimpangan #{n.id}"
            if len(streets) == 1:
                n.type = "on_street"
        return cls(nodes, edges)

    def copy(self):
        """
        Salinan untuk worker thread: objek Edge disalin (atribut lalu lintas bisa berubah),
        node, geometri, dan adjacency dipakai bersama karena tidak pernah diubah.
        """
        g = Graph.__new__(Graph)
        g.nodes = self.nodes
        g.adjacency = self.adjacency
        g.incoming = self.incoming
        g.edges = {eid: copy.copy(e) for eid, e in self.edges.items()}
        return g

    # ------------------------------------------------------------ query
    def neighbors(self, node_id):
        """Tetangga yang bisa dilalui (ruas ditutup dilewati)."""
        for nb, eid in self.adjacency[node_id]:
            edge = self.edges[eid]
            if not edge.closed:
                yield nb, edge

    def incoming_neighbors(self, node_id):
        """Persimpangan yang punya ruas terbuka MENUJU node_id (untuk pencarian dari tujuan)."""
        for u, eid in self.incoming[node_id]:
            edge = self.edges[eid]
            if not edge.closed:
                yield u, edge

    def edge_between(self, u, v, include_closed=False):
        """Ruas tercepat dari u ke v (None jika tidak ada)."""
        best = None
        for nb, eid in self.adjacency[u]:
            edge = self.edges[eid]
            if nb == v and (include_closed or not edge.closed):
                if best is None or edge.current_travel_time < best.current_travel_time:
                    best = edge
        return best

    def heuristic_km(self, a, b):
        """Jarak garis lurus antar node (km)."""
        na, nb = self.nodes[a], self.nodes[b]
        return haversine_km(na.lat, na.lon, nb.lat, nb.lon)

    def min_minutes_per_km(self):
        """Laju tercepat di graf saat ini, untuk batas bawah waktu tempuh yang tidak pernah berlebihan."""
        rates = [e.current_travel_time / e.distance for e in self.edges.values() if not e.closed and e.distance > 0]
        return min(rates) if rates else 0.0

    def nearest_node(self, lat, lon):
        return min(self.nodes.values(), key=lambda n: (n.lat - lat) ** 2 + (n.lon - lon) ** 2).id

    def path_edges(self, path):
        return [self.edge_between(u, v) for u, v in zip(path, path[1:])]

    def path_distance(self, path):
        return sum(e.distance for e in self.path_edges(path))

    def path_travel_time(self, path):
        return sum(e.current_travel_time for e in self.path_edges(path))

    def path_geometry(self, path):
        """Titik (lat, lon) rute mengikuti lekukan jalan."""
        if not path:
            return []
        n0 = self.nodes[path[0]]
        points = [(n0.lat, n0.lon)]
        for e, u in zip(self.path_edges(path), path):
            geom = e.geometry or ((self.nodes[e.source].lat, self.nodes[e.source].lon),
                                  (self.nodes[e.target].lat, self.nodes[e.target].lon))
            if e.source != u:  # ruas dua arah dilalui terbalik
                geom = geom[::-1]
            points.extend(geom[1:])
        return points

    def path_streets(self, path):
        """Urutan nama jalan yang dilalui (tanpa duplikat berturut-turut)."""
        streets = []
        for e in self.path_edges(path):
            name = e.name or "(tanpa nama)"
            if not streets or streets[-1] != name:
                streets.append(name)
        return streets

    # ------------------------------------------------------------ lalu lintas (UI sedang dinonaktifkan)
    def set_traffic(self, edge_id, level):
        self.edges[edge_id].traffic_level = level

    def set_closed(self, edge_id, closed):
        self.edges[edge_id].closed = closed

    def reset_traffic(self):
        for e in self.edges.values():
            e.traffic_level = TrafficLevel.LOW
            e.closed = False


@functools.cache
def _load():
    """Baca file peta sekali; JSON mentah (±20 MB objek Python) langsung dilepas setelah graf dibangun."""
    with gzip.open(MAP_DATA_FILE, "rt", encoding="utf-8") as f:
        data = json.load(f)
    return Graph.from_osm(data), data.get("areas", []), data.get("lines", [])


def _base_graph():
    return _load()[0]


def load_map_background():
    """(areas, lines) untuk tampilan saja: [(jenis, [(lat, lon), ...]), ...]."""
    return _load()[1:]


def load_default_graph():
    """Graf jalan Surakarta (dibaca sekali, setiap pemanggil mendapat salinan sendiri)."""
    return _base_graph().copy()


def landmark_nodes(graph):
    """{nama landmark: id persimpangan terdekat}."""
    from data.map_data import LANDMARKS
    return {name: graph.nearest_node(lat, lon) for name, lat, lon in LANDMARKS}

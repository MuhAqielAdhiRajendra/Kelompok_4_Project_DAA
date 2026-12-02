"""
Mengunduh jaringan jalan asli Solo–Klaten dari OpenStreetMap lalu menyimpannya sebagai
data/solo_map.json.gz. Cukup dijalankan sekali; aplikasi hanya membaca file hasilnya
(tidak butuh osmnx saat runtime). Unduhan koridor memakan waktu beberapa menit.

Peta bertingkat agar tetap ringan:
- di dalam kota (CITIES): semua jalan kendaraan sampai gang
- di koridor antarkota (CORRIDOR): hanya jalan utama (tol, nasional, provinsi, kabupaten)
Keduanya digabung SEBELUM disederhanakan supaya persimpangan pertemuannya tersambung.

    pip install osmnx
    python tools/build_map_data.py
"""
import gzip
import json
from pathlib import Path

import networkx as nx
import osmnx as ox

# (barat, selatan, timur, utara)
CORRIDOR = (110.57, -7.76, 110.87, -7.52)  # Solo s.d. sedikit di barat Klaten
# koridor lama sampai Yogyakarta: (110.32, -7.86, 110.87, -7.52)
CITIES = {
    "Surakarta": (110.795, -7.585, 110.862, -7.548),  # Purwosari s.d. UNS Kentingan
    "Klaten": (110.585, -7.725, 110.630, -7.690),
    # "Yogyakarta": (110.335, -7.840, 110.415, -7.755),  # dinonaktifkan: penelitian fokus Solo–Klaten
}

MAIN_FILTER = (
    '["highway"~"^(motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|'
    'tertiary|tertiary_link)$"]["access"!~"private|no"]'
)
# jalan yang bisa dilalui kendaraan, termasuk gang (residential / living_street / service umum)
CUSTOM_FILTER = (
    '["highway"~"^(trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|'
    'unclassified|residential|living_street|service)$"]'
    '["access"!~"private|no"]["area"!~"yes"]["service"!~"parking_aisle|parking|driveway|drive-through"]'
)

OUT = Path(__file__).resolve().parent.parent / "data" / "solo_map.json.gz"


# area latar (hanya tampilan, bukan bagian graf): nilai tag OSM -> jenis area
AREA_TAGS = {
    "leisure": ["park", "garden", "pitch", "stadium", "playground"],
    "landuse": ["grass", "cemetery", "recreation_ground", "village_green", "residential", "commercial", "retail"],
    "natural": ["water"],
    "waterway": ["river", "canal", "stream"],
}
GREEN = {"park", "garden", "pitch", "stadium", "playground", "grass", "cemetery", "recreation_ground",
         "village_green"}


def first(value):
    return value[0] if isinstance(value, list) else value


def ring(coords):
    return [[round(lat, 6), round(lon, 6)] for lon, lat in coords]


def background_features(bbox):
    """Taman, air, sungai, dan blok permukiman sebagai poligon/garis ringan (disederhanakan ~2 m)."""
    gdf = ox.features_from_bbox(bbox, tags=AREA_TAGS)
    areas, lines = [], []
    for _, row in gdf.iterrows():
        geom = row.geometry.simplify(0.00002)
        tag = next((row.get(k) for k in ("leisure", "natural", "waterway", "landuse")
                    if isinstance(row.get(k), str)), None)
        if geom.geom_type in ("LineString", "MultiLineString"):
            if tag in ("river", "canal", "stream"):
                for part in getattr(geom, "geoms", [geom]):
                    lines.append([tag, ring(part.coords)])
            continue
        if tag in GREEN:
            kind = "green"
        elif tag == "water" or tag in ("river", "canal"):
            kind = "water"
        elif tag in ("residential", "commercial", "retail"):
            kind = "urban"
        else:
            continue
        for poly in getattr(geom, "geoms", [geom]):
            if poly.geom_type == "Polygon" and poly.area > 0:
                areas.append([kind, ring(poly.exterior.coords)])
    return areas, lines


def main():
    G = ox.graph_from_bbox(CORRIDOR, custom_filter=MAIN_FILTER, simplify=False, retain_all=True)
    for bbox in CITIES.values():
        G = nx.compose(G, ox.graph_from_bbox(bbox, custom_filter=CUSTOM_FILTER, simplify=False, retain_all=True))
    G = ox.simplify_graph(G)
    G = ox.truncate.largest_component(G, strongly=True)  # setiap persimpangan saling terjangkau

    ids = {n: i for i, n in enumerate(G.nodes)}
    nodes = [[round(d["y"], 7), round(d["x"], 7)] for _, d in G.nodes(data=True)]
    edges = []
    for u, v, d in G.edges(data=True):
        if "geometry" in d:
            geom = [[round(lat, 7), round(lon, 7)] for lon, lat in d["geometry"].coords]
        else:
            geom = [nodes[ids[u]], nodes[ids[v]]]
        name = first(d.get("name")) or ""
        edges.append([ids[u], ids[v], round(d["length"], 2), first(d["highway"]), name, geom])

    areas, lines = [], []
    for bbox in CITIES.values():  # latar hanya di kota; koridor cukup jalannya
        a, l = background_features(bbox)
        areas += a
        lines += l

    OUT.parent.mkdir(exist_ok=True)
    with gzip.open(OUT, "wt", encoding="utf-8") as f:
        json.dump({"source": "© OpenStreetMap contributors (ODbL)", "bbox": CORRIDOR,
                   "nodes": nodes, "edges": edges, "areas": areas, "lines": lines}, f, separators=(",", ":"))
    print(f"{len(nodes)} node, {len(edges)} ruas berarah, {len(areas)} area, {len(lines)} sungai "
          f"-> {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()

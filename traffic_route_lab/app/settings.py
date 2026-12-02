"""Konstanta aplikasi yang dipakai lintas modul."""
from pathlib import Path

APP_NAME = "Traffic Route Lab"
APP_SUBTITLE = ("Penentuan Rute Tercepat Berbasis Waktu Tempuh pada Jaringan Jalan Solo–Klaten Menggunakan "
                "Algoritma Dijkstra: Perbandingan dengan BFS, Greedy, dan Backtracking")

ROOT_DIR = Path(__file__).resolve().parent.parent
MAP_DATA_FILE = ROOT_DIR / "data" / "solo_map.json.gz"  # dibuat oleh tools/build_map_data.py

# Latar peta OpenStreetMap. Koordinat scene = piksel Web Mercator pada TILE_ZOOM,
# sehingga petak peta dan graf berada di sistem koordinat yang sama.
TILE_ZOOM = 16
TILE_MAX_ZOOM = 18  # saat diperbesar, petak lebih detail dimuat untuk area yang terlihat
TILE_SIZE = 256
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
TILE_USER_AGENT = "TrafficRouteLab/1.0 (academic project, PySide6)"  # wajib menurut kebijakan tile OSM
TILE_CACHE_DIR = ROOT_DIR / ".tile_cache"
TILE_DEFAULT_OPACITY = 0.35  # petak OSM terang -> transparan bila diaktifkan di atas tema gelap

# Gaya peta gelap ala navigasi malam
MAP_STYLE = {
    "background": "#111315",
    "urban": "#15181b",
    "green": "#16241b",
    "water": "#0d1b29",
    "river": "#13304a",
    "casing": "#1a1d21",
    "minor": "#292d32",
    "main": "#383e45",
    "label": "#6f777f",
    "landmark": "#9aa3ab",
    "explore": "#087cff",
    "explore_b": "#ff4f8b",  # gelombang dari tujuan (pencarian dua arah)
    "meet": "#ffd54f",
    "alt1": "#5eead4",
    "alt2": "#c4b5fd",
    "backtrack": "#24456e",
    "prune": "#ff3b47",
    "route": "#1688ff",
    "route_casing": "#0a3d7a",
    "candidate": "#8ab4f8",
    "select": "#e8eaed",
    "start": "#00d67b",
    "goal": "#ff3b47",
}
# kelas jalan utama (lebih terang & tebal, labelnya tampil lebih dulu)
MAIN_ROADS = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary",
              "secondary_link", "tertiary", "tertiary_link"}

# Kecepatan rata-rata (km/jam) per kelas jalan OSM, kondisi lancar.
# shortcut: kecepatan per kelas jalan, bukan data lalu lintas nyata; ganti bila ada data kecepatan
ROAD_SPEEDS = {
    "motorway": 80, "motorway_link": 40,
    "trunk": 50, "trunk_link": 40, "primary": 40, "primary_link": 30, "secondary": 35, "secondary_link": 30,
    "tertiary": 30, "tertiary_link": 25, "unclassified": 25, "residential": 20, "living_street": 10,
    "service": 15,
}
ROAD_LABELS = {
    "motorway": "Jalan tol", "motorway_link": "Jalan tol (penghubung)",
    "trunk": "Jalan nasional", "trunk_link": "Jalan nasional (penghubung)", "primary": "Jalan primer",
    "primary_link": "Jalan primer (penghubung)", "secondary": "Jalan sekunder",
    "secondary_link": "Jalan sekunder (penghubung)", "tertiary": "Jalan tersier",
    "tertiary_link": "Jalan tersier (penghubung)", "unclassified": "Jalan lokal", "residential": "Jalan permukiman",
    "living_street": "Gang", "service": "Jalan layanan / gang",
}
# lebar jalan per tingkat, satuan scene (piksel zoom 16, ±2,4 m) -> ikut membesar saat zoom seperti peta sungguhan
ROAD_WIDTHS = {"main": 6.0, "minor": 3.2, "gang": 2.0}


def road_tier(highway):
    if highway in MAIN_ROADS:
        return "main"
    return "gang" if highway in ("living_street", "service") else "minor"

ALGORITHM_ORDER = ["BFS", "Greedy", "Backtracking", "Dijkstra"]
# warna per algoritma untuk mode perbandingan, tabel, dan grafik (eksplorasi selalu biru)
ALGORITHM_COLORS = {
    "BFS": "#4dd0e1",
    "Greedy": "#ffb74d",
    "Backtracking": "#ba68c8",
    "Dijkstra": "#1688ff",
}
ALGORITHM_DESCRIPTIONS = {
    "BFS": "Menelusuri per lapis; meminimalkan jumlah ruas jalan, bukan waktu tempuh.",
    "Greedy": "Greedy Best-First: selalu memilih persimpangan yang paling dekat (garis lurus) ke tujuan.",
    "Backtracking": "DFS menelusuri jalur satu per satu, mundur saat buntu, memangkas cabang yang pasti lebih lambat.",
    "Dijkstra": "Pembanding: menjamin rute dengan total waktu tempuh minimum.",
}

# Simulasi
SPEED_MIN, SPEED_MAX, SPEED_DEFAULT = 1, 3000, 300  # langkah per detik
MAX_RECORDED_STEPS = 300_000  # batas memori untuk langkah animasi
BACKTRACKING_MAX_CALLS = 3_000_000  # batas pengaman supaya tidak hang (kompleksitas eksponensial)

BENCHMARK_RUNS = (10, 50, 100)

DEFAULT_START = "Stasiun Solo Balapan"
DEFAULT_GOAL = "Keraton Surakarta"

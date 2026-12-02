"""
Perbandingan Algoritma BFS, Greedy, dan Backtracking dengan Dijkstra sebagai Pembanding
dalam Penentuan Rute Tercepat dari Lokasi Awal hingga Tujuan (Studi Kasus: Kota Surakarta)

Graf diambil dari jaringan jalan asli OpenStreetMap (osmnx):
Node  = persimpangan / belokan jalan di Surakarta (lat, lon).
Edge  = ruas jalan berarah (jalan satu arah ikut diperhitungkan), bobot = waktu tempuh (menit).
"""
import heapq
import math
import os
import random
import sys
import time
from collections import deque

import osmnx as ox

GRAPH_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "surakarta_drive.graphml")

# Kecepatan rata-rata (km/jam) per kelas jalan untuk ruas yang tidak punya tag maxspeed di OSM.
# shortcut: asumsi kecepatan dalam kota tanpa macet, ganti dengan data lalu lintas kalau ada
HWY_SPEEDS = {"trunk": 50, "trunk_link": 40, "primary": 40, "primary_link": 30, "secondary": 35,
              "secondary_link": 30, "tertiary": 30, "tertiary_link": 25, "unclassified": 25,
              "residential": 20, "living_street": 10, "service": 15, "busway": 30}

sys.setrecursionlimit(50_000)  # rute backtracking bisa melewati ratusan persimpangan


def load_graph():
    """Ambil graf jalan Surakarta (unduh sekali dari OSM, lalu pakai cache file .graphml)."""
    if os.path.exists(GRAPH_FILE):
        G = ox.load_graphml(GRAPH_FILE)
    else:
        print("Mengunduh jaringan jalan Surakarta dari OpenStreetMap...")
        G = ox.graph_from_place("Surakarta, Central Java, Indonesia", network_type="drive")
        G = ox.truncate.largest_component(G, strongly=True)  # semua node saling terjangkau
        ox.save_graphml(G, GRAPH_FILE)
    G = ox.add_edge_speeds(G, hwy_speeds=HWY_SPEEDS)
    return ox.add_edge_travel_times(G)


def build():
    G = load_graph()
    nodes = {n: (d["y"], d["x"]) for n, d in G.nodes(data=True)}
    graph = {n: {} for n in nodes}
    edges = {}
    for u, v, d in G.edges(data=True):
        minutes = d["travel_time"] / 60
        if minutes >= graph[u].get(v, math.inf):
            continue  # ada beberapa ruas paralel u->v, ambil yang tercepat
        graph[u][v] = minutes
        name = d.get("name") or "(jalan tanpa nama)"
        if isinstance(name, list):
            name = name[0]
        geom = [(lat, lon) for lon, lat in d["geometry"].coords] if "geometry" in d else [nodes[u], nodes[v]]
        edges[(u, v)] = (d["length"] / 1000, name, geom, d["speed_kph"])
    vmax = max(e[3] for e in edges.values())
    return nodes, graph, edges, vmax


NODES, GRAPH, EDGES, VMAX = build()


def haversine(a, b):
    """Jarak garis lurus (km) antara dua node."""
    (lat1, lon1), (lat2, lon2) = NODES[a], NODES[b]
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def nearest_node(lat, lon):
    return min(NODES, key=lambda n: (NODES[n][0] - lat) ** 2 + (NODES[n][1] - lon) ** 2)


def path_cost(path):
    return sum(GRAPH[u][v] for u, v in zip(path, path[1:]))


def path_km(path):
    return sum(EDGES[(u, v)][0] for u, v in zip(path, path[1:]))


def path_coords(path):
    """Titik-titik garis rute yang mengikuti lekukan jalan."""
    coords = [NODES[path[0]]]
    for u, v in zip(path, path[1:]):
        coords += EDGES[(u, v)][2][1:]
    return coords


def path_streets(path):
    """Urutan nama jalan yang dilewati (berurutan, tanpa duplikat berturut-turut)."""
    streets = []
    for u, v in zip(path, path[1:]):
        name = EDGES[(u, v)][1]
        if not streets or streets[-1] != name:
            streets.append(name)
    return streets


def rebuild(parent, goal):
    path, n = [], goal
    while n is not None:
        path.append(n)
        n = parent[n]
    return path[::-1]


# ---------------------------------------------------------------- algoritma
# Setiap fungsi mengembalikan (path, jumlah_node_dieksplorasi)

def bfs(start, goal):
    """BFS: mencari rute dengan jumlah persimpangan paling sedikit (mengabaikan bobot)."""
    queue = deque([start])
    parent = {start: None}
    explored = 0
    while queue:
        node = queue.popleft()
        explored += 1
        if node == goal:
            return rebuild(parent, goal), explored
        for nb in GRAPH[node]:
            if nb not in parent:
                parent[nb] = node
                queue.append(nb)
    return None, explored


def greedy(start, goal):
    """Greedy Best-First Search: selalu pilih node yang paling dekat (garis lurus) ke tujuan."""
    heap = [(haversine(start, goal), start)]
    parent = {start: None}
    visited = set()
    explored = 0
    while heap:
        _, node = heapq.heappop(heap)
        if node in visited:
            continue
        visited.add(node)
        explored += 1
        if node == goal:
            return rebuild(parent, goal), explored
        for nb in GRAPH[node]:
            if nb not in parent:
                parent[nb] = node
                heapq.heappush(heap, (haversine(nb, goal), nb))
    return None, explored


BACKTRACK_LIMIT = 5_000_000  # batas pengaman supaya program tidak hang (kompleksitas backtracking eksponensial)


def backtracking(start, goal):
    """
    Backtracking (DFS + branch and bound): telusuri jalur satu per satu, mundur (backtrack)
    saat buntu, dan pangkas cabang yang dipastikan tidak bisa lebih cepat dari rute terbaik.
    Pemangkasan:
      1. biaya + estimasi minimum sisa (garis lurus / kecepatan maks) >= rute terbaik
      2. node ini sudah pernah dicapai dengan biaya lebih murah lewat jalur lain
    Batas atas awal diambil dari solusi Greedy, lalu terus diperketat setiap ketemu rute lebih cepat.
    Jika BACKTRACK_LIMIT tercapai, dikembalikan rute terbaik sejauh ini.
    """
    h = {}

    def estimate(n):  # batas bawah sisa waktu (menit), tidak pernah melebihi waktu sebenarnya
        if n not in h:
            h[n] = haversine(n, goal) / VMAX * 60
        return h[n]

    # batas atas awal dari solusi greedy, tanpa ini DFS bisa menjelajah seluruh kota sebelum menemukan rute pertama
    first, _ = greedy(start, goal)
    best = {"cost": path_cost(first), "path": first}
    best_at = {}
    path = [start]
    explored = 0

    def dfs(node, cost):
        nonlocal explored
        explored += 1
        if explored > BACKTRACK_LIMIT:
            return
        if cost + estimate(node) >= best["cost"] or cost >= best_at.get(node, math.inf):
            return  # pruning
        best_at[node] = cost
        if node == goal:
            best["cost"], best["path"] = cost, path[:]
            return
        # coba dulu cabang yang paling menjanjikan supaya rute bagus cepat ketemu & pruning efektif
        for nb in sorted(GRAPH[node], key=lambda v: GRAPH[node][v] + estimate(v)):
            path.append(nb)
            dfs(nb, cost + GRAPH[node][nb])
            path.pop()  # backtrack

    dfs(start, 0.0)
    return best["path"], explored


def dijkstra(start, goal):
    """Dijkstra: rute dengan total waktu tempuh minimum (pembanding / ground truth)."""
    dist = {start: 0.0}
    parent = {start: None}
    heap = [(0.0, start)]
    visited = set()
    explored = 0
    while heap:
        d, node = heapq.heappop(heap)
        if node in visited:
            continue
        visited.add(node)
        explored += 1
        if node == goal:
            return rebuild(parent, goal), explored
        for nb, w in GRAPH[node].items():
            nd = d + w
            if nd < dist.get(nb, math.inf):
                dist[nb] = nd
                parent[nb] = node
                heapq.heappush(heap, (nd, nb))
    return None, explored


ALGORITHMS = {"BFS": bfs, "Greedy": greedy, "Backtracking": backtracking, "Dijkstra": dijkstra}

# Titik-titik terkenal di Solo untuk skenario uji (dipetakan ke persimpangan terdekat)
LANDMARKS = {
    "Bundaran Kerten": (-7.5596, 110.7860),
    "Purwosari": (-7.5627, 110.7963),
    "Stadion Manahan": (-7.5555, 110.8065),
    "Terminal Tirtonadi": (-7.5526, 110.8185),
    "Stasiun Balapan": (-7.5568, 110.8211),
    "Pura Mangkunegaran": (-7.5665, 110.8228),
    "Bundaran Gladag": (-7.5745, 110.8275),
    "Keraton Surakarta": (-7.5776, 110.8274),
    "Pasar Gede": (-7.5688, 110.8318),
    "Gading": (-7.5835, 110.8240),
    "Sangkrah": (-7.5770, 110.8390),
    "UNS Kentingan": (-7.5600, 110.8566),
}


def measure(fn, start, goal, repeat=1):
    """Waktu eksekusi rata-rata (ms)."""
    t0 = time.perf_counter()
    for _ in range(repeat):
        result = fn(start, goal)
    return result, (time.perf_counter() - t0) / repeat * 1000


def compare(a, b):
    start, goal = nearest_node(*LANDMARKS[a]), nearest_node(*LANDMARKS[b])
    print(f"\n=== {a}  ->  {b} ===")
    print(f"{'Algoritma':<13}{'Waktu tempuh':>13}{'Jarak':>10}{'Simpul':>8}"
          f"{'Dieksplor':>11}{'Eksekusi':>13}{'Selisih':>10}")
    results = {}
    for name, fn in ALGORITHMS.items():
        (path, explored), ms = measure(fn, start, goal)
        results[name] = (path, explored, ms)
    optimal = path_cost(results["Dijkstra"][0])
    for name, (path, explored, ms) in results.items():
        cost = path_cost(path)
        print(f"{name:<13}{cost:>9.2f} mnt{path_km(path):>7.2f} km{len(path):>8}"
              f"{explored:>11}{ms:>10.2f} ms{(cost - optimal) / optimal * 100:>9.1f}%")
    for name, (path, *_) in results.items():
        print(f"  {name:<12}: {' -> '.join(path_streets(path))}")
    return start, goal, results


def plot_routes(a, b, results, filename):
    """Gambar peta jaringan jalan + rute tiap algoritma (2x2 subplot) lalu simpan sebagai PNG."""
    import matplotlib
    matplotlib.use("Agg")  # simpan ke file tanpa membuka jendela
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection

    colors = {"BFS": "tab:blue", "Greedy": "tab:orange", "Backtracking": "tab:purple", "Dijkstra": "tab:green"}
    roads = [[(lon, lat) for lat, lon in e[2]] for e in EDGES.values()]
    pts = [p for path, *_ in results.values() for p in path_coords(path)]
    lats, lons = [p[0] for p in pts], [p[1] for p in pts]
    pad = 0.003
    optimal = path_cost(results["Dijkstra"][0])

    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle(f"Rute {a} → {b}", fontsize=15, fontweight="bold")
    for ax, (name, (path, explored, ms)) in zip(axes.flat, results.items()):
        ax.add_collection(LineCollection(roads, colors="lightgray", linewidths=0.6, zorder=1))
        route = path_coords(path)
        ax.plot([p[1] for p in route], [p[0] for p in route], color=colors[name], lw=3, zorder=3)
        ax.scatter([NODES[n][1] for n in path], [NODES[n][0] for n in path], s=8,
                   color=colors[name], edgecolor="black", linewidth=0.3, zorder=4)
        ax.scatter(NODES[path[0]][1], NODES[path[0]][0], s=150, color="red", marker="s", zorder=5, label="Awal")
        ax.scatter(NODES[path[-1]][1], NODES[path[-1]][0], s=220, color="gold", edgecolor="black",
                   marker="*", zorder=5, label="Tujuan")
        cost = path_cost(path)
        ax.set_title(f"{name}: {cost:.2f} mnt, {path_km(path):.2f} km, {len(path)} simpul | "
                     f"eksplor {explored} node | +{(cost - optimal) / optimal * 100:.1f}%",
                     fontsize=10, color=colors[name])
        ax.set_xlim(min(lons) - pad, max(lons) + pad)
        ax.set_ylim(min(lats) - pad, max(lats) + pad)
        ax.set_aspect("equal")
        ax.tick_params(labelsize=7)
        ax.legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(filename, dpi=150)
    plt.close(fig)
    print(f"  Peta disimpan: {filename}")


def self_check(pairs=20):
    """Dijkstra & Backtracking harus selalu optimal dan sama; BFS & Greedy tidak boleh lebih baik."""
    rng = random.Random(1)
    ids = list(NODES)
    stopped = 0
    for _ in range(pairs):
        s, g = rng.sample(ids, 2)
        opt = path_cost(dijkstra(s, g)[0])
        bt_path, bt_explored = backtracking(s, g)
        if bt_explored > BACKTRACK_LIMIT:
            stopped += 1  # dihentikan: hanya dijamin tidak lebih buruk dari greedy
        else:
            assert abs(path_cost(bt_path) - opt) < 1e-9, (s, g)
        assert path_cost(bt_path) >= opt - 1e-9, (s, g)
        assert path_cost(bfs(s, g)[0]) >= opt - 1e-9, (s, g)
        assert path_cost(greedy(s, g)[0]) >= opt - 1e-9, (s, g)
    print(f"Self-check OK: {pairs} pasangan rute acak diuji "
          f"({stopped} kali backtracking dihentikan karena melebihi {BACKTRACK_LIMIT:,} node).")


if __name__ == "__main__":
    print(f"Graf Surakarta (OSM): {len(NODES)} node (persimpangan/belokan), {len(EDGES)} ruas jalan berarah")
    self_check()
    os.makedirs("peta", exist_ok=True)
    for a, b in [("Bundaran Kerten", "UNS Kentingan"), ("Terminal Tirtonadi", "Gading"),
                 ("Purwosari", "Pasar Gede"), ("Stadion Manahan", "Sangkrah"),
                 ("Keraton Surakarta", "Terminal Tirtonadi")]:
        _, _, results = compare(a, b)
        plot_routes(a, b, results, f"peta/rute_{a.split()[-1]}_{b.split()[-1]}.png")

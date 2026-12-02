from algorithms.backtracking import backtracking
from algorithms.bfs import bfs
from algorithms.dijkstra import dijkstra
from algorithms.greedy import greedy

ALGORITHMS = {"BFS": bfs, "Greedy": greedy, "Backtracking": backtracking, "Dijkstra": dijkstra}


def algorithm_options(name, exhaustive_backtracking=False, bidirectional=False):
    if name == "Backtracking":  # backtracking selalu satu arah
        return {"prune": not exhaustive_backtracking}
    return {"bidirectional": bidirectional}


def run_algorithm(name, graph, start, goal, **options):
    """
    Jalankan dua kali: tanpa pencatatan langkah untuk waktu eksekusi murni,
    lalu dengan pencatatan langkah untuk animasi. Waktu yang dilaporkan dari run pertama.
    """
    fn = ALGORITHMS[name]
    timed = fn(graph, start, goal, record_steps=False, **options)
    result = fn(graph, start, goal, record_steps=True, **options)
    result.execution_time = timed.execution_time
    return result


def run_all(graph, start, goal, names=None, exhaustive_backtracking=False, bidirectional=False):
    """
    Untuk mode perbandingan: hanya rute & metrik (sekali jalan, tanpa langkah animasi karena tidak diputar).
    Hasil dan waktu eksekusi sama dengan run_algorithm; Backtracking tidak lagi menyimpan 300 ribu event percuma.
    """
    return {n: ALGORITHMS[n](graph, start, goal, record_steps=False,
                             **algorithm_options(n, exhaustive_backtracking, bidirectional))
            for n in (names or ALGORITHMS)}

"""Ringkasan perbandingan hasil algoritma terhadap Dijkstra."""


def gap_percent(value, optimal):
    return (value - optimal) / optimal * 100 if optimal > 0 else 0.0


def is_optimal(result, optimal_time):
    return result.success and result.total_travel_time - optimal_time < 1e-9


def conclusions(results, graph):
    """Kalimat analisis otomatis dari hasil semua algoritma (dict nama -> AlgorithmResult)."""
    ref = results.get("Dijkstra")
    if ref is None or not ref.success:
        return ["Tujuan tidak dapat dijangkau — tidak ada rute yang bisa dibandingkan."]
    optimal = ref.total_travel_time
    ok = [n for n, r in results.items() if is_optimal(r, optimal)]
    lines = [f"Rute tercepat {optimal:.2f} menit ({ref.total_distance:.2f} km) ditemukan oleh: {', '.join(ok)}."]
    for n, r in results.items():
        if n in ok or not r.success:
            continue
        ref_streets = set(graph.path_streets(ref.path))
        detour = [s for s in graph.path_streets(r.path) if s not in ref_streets]
        via = f", lewat {', '.join(detour[:4])}" if detour else ""
        lines.append(f"{n} tidak optimal: {r.total_travel_time:.2f} mnt "
                     f"(+{gap_percent(r.total_travel_time, optimal):.1f}%){via}.")
    fewest_edges = min((r for r in results.values() if r.success), key=lambda r: len(r.path))
    lines.append(f"Ruas jalan paling sedikit: {fewest_edges.algorithm} ({len(fewest_edges.path) - 1} ruas).")
    least = min(results.values(), key=lambda r: r.visited_count)
    most = max(results.values(), key=lambda r: r.visited_count)
    lines.append(f"Kunjungan node paling sedikit: {least.algorithm} ({least.visited_count}); "
                 f"paling banyak: {most.algorithm} ({most.visited_count}).")
    fastest = min(results.values(), key=lambda r: r.execution_time)
    lines.append(f"Eksekusi tercepat: {fastest.algorithm} ({fastest.execution_time:.4f} ms).")
    bt = results.get("Backtracking")
    if bt and bt.message:
        lines.append(f"Catatan Backtracking: {bt.message}")
    return lines

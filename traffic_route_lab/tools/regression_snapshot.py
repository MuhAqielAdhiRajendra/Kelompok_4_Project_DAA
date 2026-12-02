"""Sidik jari hasil algoritma (rute, biaya, visited, explored, backtrack, cadangan) untuk memastikan optimasi
tidak mengubah hasil penelitian.  python tools/regression_snapshot.py save|check"""
import hashlib, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.graph import load_default_graph, landmark_nodes
from algorithms import ALGORITHMS, algorithm_options

OUT = Path(__file__).resolve().parent / "regression_baseline.json"

def snapshot():
    g = load_default_graph(); lm = landmark_nodes(g); rng = random.Random(11)
    pairs = [(lm[a], lm[b]) for a, b in [("Stasiun Solo Balapan", "Keraton Surakarta"),
             ("Terminal Tirtonadi", "Gading"), ("Pasar Gede", "Pura Mangkunegaran")]]
    pairs += [tuple(rng.sample(list(g.nodes), 2)) for _ in range(5)]
    out = {}
    for s, t in pairs:
        for name in ALGORITHMS:
            for bidir in ((False, True) if name != "Backtracking" else (False,)):
                r = ALGORITHMS[name](g, s, t, record_steps=True, **algorithm_options(name, False, bidir))
                steps = hashlib.sha1(repr([(e.kind.value, e.node, e.edge, e.side) for e in r.steps]).encode()).hexdigest()
                out[f"{s}->{t}|{name}|{'2arah' if bidir else '1arah'}"] = {
                    "path": hashlib.sha1(",".join(r.path).encode()).hexdigest(), "cost": round(r.total_travel_time, 9),
                    "km": round(r.total_distance, 9), "visited": r.visited_count, "explored": r.explored_edges,
                    "backtracks": r.backtracking_count, "alts": [round(g.path_travel_time(p), 9) for p in r.alternatives],
                    "steps_count": len(r.steps), "steps_sha": steps}
    return out

if __name__ == "__main__":
    snap = snapshot()
    if sys.argv[1] == "save":
        OUT.write_text(json.dumps(snap, indent=1)); print(f"disimpan {len(snap)} kasus")
    else:
        base = json.loads(OUT.read_text()); bad = [k for k in base if base[k] != snap.get(k)]
        print(f"{len(base) - len(bad)}/{len(base)} kasus identik"); [print("BEDA:", k, base[k], snap.get(k)) for k in bad[:5]]
        sys.exit(1 if bad else 0)

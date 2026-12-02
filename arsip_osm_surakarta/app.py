"""
UI peta interaktif: pilih titik awal & tujuan di peta Surakarta,
lalu bandingkan rute BFS, Greedy, Backtracking, dan Dijkstra.

Jalankan: python app.py
"""
import tkinter as tk
from tkinter import ttk, messagebox

import tkintermapview

from rute_surakarta import NODES, ROADS, ALGORITHMS, measure, path_cost, path_km

# warna, ketebalan — Dijkstra paling tebal di bawah supaya rute yang sama tetap terlihat bertumpuk
STYLE = {
    "Dijkstra": ("#2e7d32", 12),
    "Backtracking": ("#8e24aa", 8),
    "BFS": ("#1e88e5", 5),
    "Greedy": ("#fb8c00", 2),
}
LABELS = {f"{name} ({n})": n for n, (name, _, _) in NODES.items()}


def label(n):
    return f"{NODES[n][0]} ({n})"


class App:
    def __init__(self, root):
        self.root = root
        root.title("Rute Tercepat Surakarta — BFS vs Greedy vs Backtracking vs Dijkstra")
        root.geometry("1450x820")

        panel = ttk.Frame(root, padding=10)
        panel.pack(side="left", fill="y")
        self.map = tkintermapview.TkinterMapView(root, corner_radius=0)
        self.map.pack(side="right", fill="both", expand=True)
        self.map.set_position(-7.5660, 110.8220)
        self.map.set_zoom(14)
        self.map.add_left_click_map_command(self.on_map_click)

        self.vars = {}
        for kind, text in [("start", "Titik Awal"), ("goal", "Titik Tujuan")]:
            ttk.Label(panel, text=text, font=("Arial", 10, "bold")).pack(anchor="w")
            self.vars[kind] = tk.StringVar()
            cb = ttk.Combobox(panel, textvariable=self.vars[kind], values=list(LABELS), state="readonly", width=45)
            cb.pack(anchor="w", pady=(0, 6))
            cb.bind("<<ComboboxSelected>>", lambda e, k=kind: self.set_point(k, LABELS[self.vars[k].get()]))

        self.hint = ttk.Label(panel, foreground="#d32f2f")
        self.hint.pack(anchor="w")
        buttons = ttk.Frame(panel)
        buttons.pack(fill="x", pady=8)
        ttk.Button(buttons, text="▶ Jalankan Algoritma", command=self.run).pack(side="left", expand=True, fill="x")
        ttk.Button(buttons, text="Reset", command=self.reset).pack(side="left", padx=(6, 0))

        ttk.Label(panel, text="Tampilkan rute:", font=("Arial", 10, "bold")).pack(anchor="w", pady=(6, 0))
        self.show = {}
        for name, (color, _) in STYLE.items():
            self.show[name] = tk.BooleanVar(value=True)
            tk.Checkbutton(panel, text=name, variable=self.show[name], fg=color, font=("Arial", 10, "bold"),
                           command=self.draw_routes).pack(anchor="w")

        cols = ("Waktu", "Jarak", "Simpul", "Eksplor", "Eksekusi", "Selisih")
        self.table = ttk.Treeview(panel, columns=cols, height=4)
        self.table.heading("#0", text="Algoritma")
        self.table.column("#0", width=95)
        for c, unit in zip(cols, ["mnt", "km", "", "node", "ms", "%"]):
            self.table.heading(c, text=f"{c} ({unit})" if unit else c)
            self.table.column(c, width=82, anchor="e")
        for name, (color, _) in STYLE.items():
            self.table.tag_configure(name, foreground=color)
        self.table.pack(fill="x", pady=8)

        self.summary = tk.Text(panel, width=58, height=22, wrap="word", font=("Consolas", 9))
        self.summary.pack(fill="both", expand=True)

        self.points = {"start": None, "goal": None}
        self.point_markers = {}
        self.route_paths = []
        self.results = None
        self.next_pick = "start"
        self.draw_network()
        self.update_hint()

    def draw_network(self):
        for a, b, _ in ROADS:
            self.map.set_path([NODES[a][1:], NODES[b][1:]], color="#9e9e9e", width=3)
        for n, (_, lat, lon) in NODES.items():
            self.map.set_marker(lat, lon, text=n, font=("Arial", 8), text_color="#424242",
                                marker_color_circle="white", marker_color_outside="#757575",
                                command=lambda m, n=n: self.set_point(self.next_pick, n))

    def update_hint(self):
        self.hint.config(text=f"Klik peta/persimpangan untuk memilih {'AWAL' if self.next_pick == 'start' else 'TUJUAN'}")

    def on_map_click(self, coords):
        lat, lon = coords
        nearest = min(NODES, key=lambda k: (NODES[k][1] - lat) ** 2 + (NODES[k][2] - lon) ** 2)
        self.set_point(self.next_pick, nearest)

    def set_point(self, kind, n):
        self.points[kind] = n
        self.vars[kind].set(label(n))
        if kind in self.point_markers:
            self.point_markers[kind].delete()
        color = "#d32f2f" if kind == "start" else "#2e7d32"
        prefix = "AWAL: " if kind == "start" else "TUJUAN: "
        self.point_markers[kind] = self.map.set_marker(
            NODES[n][1], NODES[n][2], text=prefix + NODES[n][0], font=("Arial", 10, "bold"),
            text_color=color, marker_color_circle="white", marker_color_outside=color)
        self.next_pick = "goal" if kind == "start" else "start"
        self.update_hint()
        self.clear_results()  # hasil lama tidak berlaku lagi

    def clear_results(self):
        self.results = None
        self.draw_routes()
        self.table.delete(*self.table.get_children())
        self.summary.delete("1.0", "end")

    def reset(self):
        for m in self.point_markers.values():
            m.delete()
        self.point_markers.clear()
        self.points = {"start": None, "goal": None}
        for v in self.vars.values():
            v.set("")
        self.next_pick = "start"
        self.update_hint()
        self.clear_results()

    def run(self):
        s, g = self.points["start"], self.points["goal"]
        if not s or not g:
            messagebox.showwarning("Belum lengkap", "Pilih titik awal dan tujuan dulu.")
            return
        if s == g:
            messagebox.showwarning("Titik sama", "Titik awal dan tujuan tidak boleh sama.")
            return

        self.results = {}
        for name in STYLE:
            (path, explored), ms = measure(ALGORITHMS[name], s, g, repeat=50)
            self.results[name] = (path, explored, ms)
        optimal = path_cost(self.results["Dijkstra"][0])

        self.table.delete(*self.table.get_children())
        for name, (path, explored, ms) in self.results.items():
            cost = path_cost(path)
            self.table.insert("", "end", text=name, tags=(name,), values=(
                f"{cost:.2f}", f"{path_km(path):.2f}", len(path), explored, f"{ms:.4f}",
                f"+{(cost - optimal) / optimal * 100:.1f}"))

        self.draw_routes()
        nodes = {n for path, *_ in self.results.values() for n in path}
        lats = [NODES[n][1] for n in nodes]
        lons = [NODES[n][2] for n in nodes]
        pad = 0.002
        self.map.fit_bounding_box((max(lats) + pad, min(lons) - pad), (min(lats) - pad, max(lons) + pad))
        self.write_summary(s, g, optimal)

    def draw_routes(self):
        for p in self.route_paths:
            p.delete()
        self.route_paths = []
        if not self.results:
            return
        for name, (color, width) in STYLE.items():
            if self.show[name].get():
                path = self.results[name][0]
                self.route_paths.append(self.map.set_path([NODES[n][1:] for n in path], color=color, width=width))

    def write_summary(self, s, g, optimal):
        r = self.results
        best_path = r["Dijkstra"][0]
        lines = [f"RUTE: {NODES[s][0]} → {NODES[g][0]}", ""]
        for name, (path, explored, ms) in r.items():
            lines.append(f"[{name}]")
            lines.append("  " + " → ".join(path))
        lines += ["", "ANALISIS:"]

        optimal_algos = [n for n in r if path_cost(r[n][0]) - optimal < 1e-9]
        other = [n for n in r if n not in optimal_algos]
        lines.append(f"• Optimal (rute tercepat {optimal:.2f} mnt): {', '.join(optimal_algos)}")
        for n in other:
            path = r[n][0]
            cost = path_cost(path)
            detour = [x for x in path if x not in best_path]
            lines.append(f"• {n} TIDAK optimal: {cost:.2f} mnt (+{cost - optimal:.2f} mnt, "
                         f"+{(cost - optimal) / optimal * 100:.1f}%), lewat {', '.join(detour) or 'urutan berbeda'}")
        fewest = min(r, key=lambda n: len(r[n][0]))
        lines.append(f"• Belokan paling sedikit: {fewest} ({len(r[fewest][0])} simpul)")
        least = min(r, key=lambda n: r[n][1])
        most = max(r, key=lambda n: r[n][1])
        lines.append(f"• Eksplorasi paling sedikit: {least} ({r[least][1]} node), "
                     f"paling banyak: {most} ({r[most][1]} node)")
        fastest = min(r, key=lambda n: r[n][2])
        lines.append(f"• Eksekusi tercepat: {fastest} ({r[fastest][2]:.4f} ms)")
        if not other:
            lines.append("• Semua algoritma menemukan rute tercepat yang sama untuk pasangan titik ini.")

        self.summary.delete("1.0", "end")
        self.summary.insert("1.0", "\n".join(lines))


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()

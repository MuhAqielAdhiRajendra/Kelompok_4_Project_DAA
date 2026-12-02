"""Grafik riset Matplotlib dari hasil benchmark."""
from app.settings import ALGORITHM_COLORS

DARK = {"bg": "#16191c", "text": "#d7dce1", "muted": "#7d868f", "grid": "#2c3137"}
LIGHT = {"bg": "#ffffff", "text": "#1f2937", "muted": "#4b5563", "grid": "#d1d5db"}


def draw_benchmark(fig, stats, dark=True):
    """dark=True untuk tampilan di aplikasi, dark=False untuk PNG makalah (latar putih)."""
    t = DARK if dark else LIGHT
    fig.clear()
    fig.set_facecolor(t["bg"])
    if not stats:
        return
    names = list(stats)
    colors = [ALGORITHM_COLORS[n] for n in names]
    runs = next(iter(stats.values())).runs
    panels = [
        ("Waktu eksekusi rata-rata (ms) ± std dev", [s.avg_ms for s in stats.values()],
         [s.std_ms for s in stats.values()], "{:.4f}"),
        ("Node dikunjungi (rata-rata)", [s.avg_nodes for s in stats.values()], None, "{:.0f}"),
        ("Waktu tempuh rute (menit)", [s.travel_time for s in stats.values()], None, "{:.2f}"),
    ]
    axes = fig.subplots(len(panels), 1)
    for ax, (title, values, err, fmt) in zip(axes, panels):
        ax.set_facecolor(t["bg"])
        y = range(len(names))
        bars = ax.barh(y, values, xerr=err, capsize=3 if err else 0, color=colors, height=0.6,
                       error_kw={"ecolor": t["text"]})
        ax.set_yticks(list(y), names, fontsize=8, color=t["text"])
        ax.invert_yaxis()
        ax.set_title(title, fontsize=9, fontweight="bold", loc="left", color=t["text"])
        ax.tick_params(axis="x", labelsize=7, colors=t["muted"])
        ax.tick_params(axis="y", colors=t["muted"])
        ax.grid(axis="x", color=t["grid"], linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(t["grid"])
        ax.set_xlim(0, max(v + (e or 0) for v, e in zip(values, err or [0] * len(values))) * 1.25 or 1)
        for bar, v, e in zip(bars, values, err or [0] * len(values)):
            ax.annotate(fmt.format(v), (v + e, bar.get_y() + bar.get_height() / 2), color=t["text"],
                        va="center", fontsize=7, xytext=(4, 0), textcoords="offset points")
    fig.suptitle(f"Benchmark {runs}× run per algoritma", fontsize=10, color=t["text"])

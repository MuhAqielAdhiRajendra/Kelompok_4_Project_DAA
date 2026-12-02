"""
Skenario lalu lintas siap pakai — DINONAKTIFKAN SEMENTARA.
Format tiap entri: (node_a, node_b, level, ditutup) — level: LOW / MEDIUM / HIGH / JAM.

Skenario lama di bawah dibuat untuk peta kota fiktif (ID N01–N40) sehingga tidak berlaku
untuk graf OSM Surakarta. Untuk mengaktifkan lagi: isi ulang dengan ID node OSM, lalu
hapus tanda komentar pada bagian lalu lintas di app/main_window.py dan ui/sidebar.py.
"""

SCENARIOS = {
    "Normal (lancar)": [],
    # "Jam sibuk pagi": [
    #     ("N18", "N19", "HIGH", False),
    #     ("N19", "N20", "JAM", False),
    #     ("N20", "N21", "JAM", False),
    #     ("N21", "N22", "HIGH", False),
    #     ("N11", "N19", "HIGH", False),
    # ],
    # "Akhir pekan": [
    #     ("N12", "N13", "HIGH", False),
    #     ("N37", "N38", "JAM", False),
    # ],
    # "Perbaikan jalan": [
    #     ("N20", "N21", "LOW", True),
    #     ("N22", "N30", "LOW", True),
    # ],
}

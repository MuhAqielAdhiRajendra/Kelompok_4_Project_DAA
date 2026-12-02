"""
Titik-titik terkenal di Solo dan Klaten untuk memilih awal/tujuan dengan cepat.
Koordinat dipetakan ke persimpangan OSM terdekat saat aplikasi berjalan.
Jaringan jalannya sendiri ada di solo_map.json.gz (lihat tools/build_map_data.py).
"""

LANDMARKS = [
    ("Stasiun Solo Balapan", -7.5568, 110.8211),
    ("Terminal Tirtonadi", -7.5526, 110.8185),
    ("Stadion Manahan", -7.5555, 110.8065),
    ("Purwosari", -7.5627, 110.7963),
    ("Solo Grand Mall", -7.5675, 110.8110),
    ("Taman Sriwedari", -7.5684, 110.8145),
    ("Pura Mangkunegaran", -7.5665, 110.8228),
    ("Balai Kota Surakarta", -7.5693, 110.8291),
    ("Pasar Gede", -7.5688, 110.8318),
    ("Benteng Vastenburg", -7.5734, 110.8301),
    ("Bundaran Gladag", -7.5745, 110.8275),
    ("Pasar Klewer", -7.5753, 110.8255),
    ("Keraton Surakarta", -7.5776, 110.8274),
    ("Gading", -7.5835, 110.8240),
    ("Sangkrah", -7.5770, 110.8390),
    ("Stasiun Jebres", -7.5622, 110.8385),
    ("UNS Kentingan", -7.5600, 110.8566),
    # Klaten
    ("Alun-Alun Klaten", -7.7056, 110.6066),
    ("Stasiun Klaten", -7.7088, 110.6011),
    # Disembunyikan: penelitian dibatasi ke Solo Raya. Hapus tanda # untuk menampilkan lagi.
    # # koridor (hanya jalan utama)
    # ("Candi Prambanan", -7.7520, 110.4915),
    # # Yogyakarta
    # ("Tugu Yogyakarta", -7.7829, 110.3671),
    # ("Stasiun Tugu Yogyakarta", -7.7893, 110.3634),
    # ("Malioboro", -7.7926, 110.3657),
    # ("Keraton Yogyakarta", -7.8053, 110.3642),
    # ("Alun-Alun Kidul Yogyakarta", -7.8118, 110.3633),
    # ("UGM Bulaksumur", -7.7713, 110.3775),
]

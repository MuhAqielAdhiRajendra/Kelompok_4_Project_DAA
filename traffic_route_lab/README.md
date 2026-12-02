# Traffic Route Lab

**Penentuan Rute Tercepat Berbasis Waktu Tempuh pada Jaringan Jalan Solo–Klaten Menggunakan Algoritma Dijkstra: Perbandingan dengan BFS, Greedy, dan Backtracking**

Aplikasi desktop Python (PySide6) yang memvisualisasikan dan membandingkan empat algoritma pencarian rute
pada **jaringan jalan asli Solo–Klaten** dari OpenStreetMap:

- **15.527 persimpangan** (node) dan **40.365 ruas jalan berarah** (edge).
- Peta **bertingkat**: di dalam kota Surakarta dan Klaten semua jalan sampai **gang kecil**
  (`living_street`, `service`); di koridor antarkota hanya **jalan utama** (tol, nasional, provinsi, kabupaten).
- **Jalan satu arah** dipatuhi; ruas **jalan tol** di koridor ikut dimuat (80 km/jam).
- Setiap ruas menyimpan geometri jalan asli, jadi animasi dan rute mengikuti lekukan jalan, bukan garis lurus.

Peta digambar sendiri bergaya **navigasi malam ala Google Maps** (dark map): latar arang, jalan abu gelap,
label nama jalan mengikuti arah jalan, taman, sungai, dan blok permukiman dari OSM. Pencarian algoritma tampil
sebagai jalan yang menyala dan menyebar di sepanjang jalan, dari titik awal **dan** dari tujuan.

## Instalasi & menjalankan

Butuh Python 3.12+ (diuji di Windows 11, Python 3.14).

```bash
pip install -r requirements.txt
python main.py
```

Menjalankan test (43 test):

```bash
python -m pytest
```

Aplikasi berjalan **sepenuhnya offline**: jalan, taman, dan sungai sudah ada di `data/solo_map.json.gz` (1,7 MB).
Petak OSM asli (terang) bisa dinyalakan opsional dari panel *Tampilan Peta*. Fitur ini butuh internet, hasilnya
di-cache di `.tile_cache/`, dan saat diperbesar petak zoom 17–18 dimuat otomatis.

### Memperbarui data jalan (opsional)

```bash
pip install osmnx
python tools/build_map_data.py
```

Area dan jenis jalan diatur di `tools/build_map_data.py` (`BBOX`, `CUSTOM_FILTER`, `AREA_TAGS`).
Aplikasi sendiri tidak membutuhkan `osmnx`.

## Cara pakai

| Aksi | Cara |
|---|---|
| Zoom | scroll mouse. Jalan ikut melebar, label jalan kecil dan gang muncul saat diperbesar |
| Geser peta | seret dengan klik kiri |
| Pilih awal/tujuan | dropdown 19 landmark (Solo dan Klaten) di panel kiri, atau **klik kanan di mana saja** pada peta (persimpangan terdekat dipilih, termasuk di gang) |
| Info jalan | klik sebuah jalan: popup berisi nama, kelas jalan, satu arah atau tidak, panjang, dan waktu tempuh |
| Animasi satu algoritma | pilih algoritma → **Visualisasikan Algoritma** |
| Kontrol animasi | Play, Pause/Lanjut, Step, Akhir, Reset, slider kecepatan 1–3000 langkah/detik (Spasi = play/pause, → = step) |
| Pencarian dua arah | checkbox **Dua arah (awal dan tujuan), 3 rute** (aktif secara default) |
| Batalkan pencarian | **Batalkan pencarian**. Mengganti awal/tujuan saat pencarian berjalan juga membatalkannya; hasil lama tidak ditampilkan |
| Bandingkan 4 algoritma | **Bandingkan Semua Algoritma** → tab **Perbandingan** (tabel, analisis otomatis, semua rute ditumpuk di peta) |
| Benchmark 10/50/100 run | tab **Riset** → **Jalankan Benchmark**. Grafik bisa disimpan sebagai PNG berlatar putih untuk makalah |
| Kembali ke seluruh peta | **Tampilkan seluruh peta**; **Lihat rute** memperbesar ke area awal–tujuan |

### Arti warna di peta

| Tampilan | Arti |
|---|---|
| Bulatan hijau / pin merah | titik awal / tujuan |
| Biru menyala | jalan yang dijelajahi dari **titik awal** |
| Merah muda menyala | jalan yang dijelajahi dari **tujuan** (mode dua arah) |
| Titik kuning "Tabrakan k" + garis putus-putus | kedua gelombang bersentuhan dan membentuk kandidat rute |
| Biru gelap | jalan yang ditinggalkan saat Backtracking mundur |
| Merah titik-titik | cabang yang dipangkas Backtracking |
| Putus-putus biru muda | rute terbaik sementara (Backtracking) |
| Titik putih bercincin | persimpangan yang sedang diproses, dengan nilainya (biaya untuk Dijkstra/Backtracking, jarak untuk Greedy) |
| Biru tebal | **rute utama** (jejak eksplorasi meredup agar rute menonjol) |
| Hijau toska / ungu | **rute cadangan 1 / 2**, beserta label waktu tempuhnya |

## Model graf & bobot

- **Node** = persimpangan atau ujung jalan OSM. Namanya diambil dari nama jalan yang bertemu di sana
  (misalnya `Jalan Gajah Mada / Jalan Monginsidi`).
- **Edge** = ruas jalan **berarah**: jalan dua arah dipecah jadi dua ruas, jalan satu arah hanya satu ruas.
  Setiap ruas menyimpan panjang, kelas jalan, nama, dan geometri (polyline).
- **Bobot** = waktu tempuh (menit) = panjang ÷ kecepatan rata-rata kelas jalan
  (`app/settings.py → ROAD_SPEEDS`, misalnya jalan primer 40 km/jam, permukiman 20 km/jam, gang 10–15 km/jam).
- **Heuristik** (Greedy, batas bawah Backtracking) = jarak garis lurus (haversine).

> Fitur lalu lintas (kepadatan, penutupan jalan, skenario) **dinonaktifkan sementara**. Kodenya di-comment
> di `app/main_window.py` dan `ui/sidebar.py`. Model bobotnya (`TrafficLevel`, `Edge.closed`) tetap ada dan
> teruji, jadi bisa diaktifkan lagi. Skenario lama di `data/traffic_scenarios.py` dibuat untuk peta fiktif
> dan perlu diisi ulang dengan ID node OSM.

## Algoritma

Semua algoritma ditulis manual (tanpa NetworkX), termasuk min-heap-nya (`algorithms/priority_queue.py`).

| Algoritma | Strategi | Optimal (waktu)? |
|---|---|---|
| **BFS** | antrean FIFO, menjelajah per lapis | Tidak, karena meminimalkan jumlah ruas |
| **Greedy Best-First** | min-heap berdasarkan jarak garis lurus ke tujuan | Tidak, bisa berbelok-belok lewat gang |
| **Backtracking** | DFS iteratif atas jalur sederhana + mundur, dengan *branch and bound* (lihat di bawah) | Ya |
| **Dijkstra** | min-heap berdasarkan total waktu tempuh | Ya, sebagai pembanding |

### Backtracking (branch and bound)

DFS menelusuri jalur satu per satu tanpa mengulang persimpangan, lalu mundur saat buntu. Agar layak dijalankan
di peta 9 ribu node, cabang dipangkas bila:

1. `waktu sejauh ini + estimasi minimum sisa ≥ rute terbaik`. Estimasinya jarak garis lurus × laju tercepat,
   jadi tidak pernah melebihi waktu sebenarnya;
2. persimpangan itu sudah pernah dicapai dengan waktu lebih cepat.

Batas awal "rute terbaik" diambil dari **solusi Greedy**, lalu terus diperketat. Kedua aturan tidak pernah
membuang rute optimal, jadi hasilnya tetap optimal (diuji terhadap Dijkstra). Sebelum menelusur, keterjangkauan
tujuan dicek dulu supaya kasus buntu langsung gagal. Mode *exhaustive* (tanpa pruning) tersedia, tetapi di peta
asli selalu berhenti di batas 3 juta kunjungan karena kompleksitasnya eksponensial.

### Pencarian dua arah + rute cadangan (default aktif)

BFS, Greedy, dan Dijkstra memancar dari **titik awal dan tujuan sekaligus**, bergantian
(`algorithms/bidirectional.py`):

1. Gelombang dari awal menelusuri ruas keluar. Gelombang dari tujuan menelusuri ruas **masuk**, jadi
   jalan satu arah tetap dihormati.
2. Saat kedua gelombang **bersentuhan**, terbentuk kandidat rute
   `awal → … → titik temu → … → tujuan`.
3. Pencarian berlanjut sampai **3 rute yang cukup berbeda** terkumpul: rute utama + cadangan 1 & 2.
   Rute dianggap sama bila lebih dari 70% ruasnya berimpit.

| Algoritma | Rute utama |
|---|---|
| BFS, Greedy | tabrakan pertama |
| Dijkstra | rute tercepat. Pencarian berhenti saat `min_awal + min_tujuan ≥ rute terbaik` (kriteria Dijkstra dua arah), jadi tetap optimal |

Backtracking selalu satu arah. Checkbox dua arah juga berlaku untuk tab Perbandingan dan benchmark.
Kalau tidak ada rute yang cukup berbeda, cadangannya bisa kurang dari dua.

### Hasil & pengukuran

Setiap algoritma mengembalikan `AlgorithmResult` berisi `path`, `total_distance`, `total_travel_time`,
`visited_nodes`, `explored_edges`, `execution_time`, `success`, `steps`, `backtracking_count`, dan
`alternatives` (rute cadangan).

Waktu eksekusi diukur dengan `time.perf_counter()` pada run **tanpa** pencatatan langkah, jadi tidak termasuk
animasi atau rendering. Benchmark menghitung rata-rata, min, maks, standar deviasi, dan rata-rata node dikunjungi.

### Tiga skenario jarak (mode satu arah)

| Skenario | Dijkstra (optimal) | BFS | Greedy | Backtracking |
|---|---|---|---|---|
| **Jauh**: Stasiun Solo Balapan → Alun-Alun Klaten (35 km) | 45,8 mnt · 0,06 dtk | +90% | +74% | **gagal optimal**: berhenti di 3 juta kunjungan (±8 dtk), hasilnya rute terbaik sementara (+66%) |
| **Dekat**: Stasiun Solo Balapan → Keraton Surakarta (3,6 km) | 6,9 mnt | +65% | +142% | optimal · 1,4 dtk, 304 ribu kunjungan |
| **Dekat banget**: Bundaran Gladag → Pasar Klewer (0,4 km) | 1,2 mnt | +0,5% | +36% | optimal · 0,05 dtk |

Temuan utama:
- Dijkstra selalu optimal; rute Solo–Klaten-nya tidak melewati jalan tol.
- **Backtracking** layak di jarak pendek, tetapi untuk jarak antarkota ruang pencariannya terlalu besar dan
  berhenti di batas pengaman sebelum menemukan rute yang lebih baik dari batas awalnya (Greedy).
- **BFS** makin buruk di koridor antarkota: ruas jalan pedesaan panjang dengan sedikit persimpangan, jadi
  "jumlah ruas paling sedikit" justru memutar jauh lewat jalan desa.
- Di jarak sangat dekat, keempat algoritma hampir sama.

## Struktur

```
main.py                 titik masuk aplikasi
app/                    jendela utama, tema gelap, konstanta & gaya peta (settings.py)
ui/                     peta (QGraphicsView), sidebar, kontrol simulasi, panel hasil/perbandingan/riset
core/                   Graph (adjacency list berarah), Node, Edge, TrafficLevel
algorithms/             bfs, greedy, backtracking, dijkstra, bidirectional, min-heap, objek hasil
simulation/             StepEvent, SimulationController (QTimer), animasi, worker QThreadPool
analytics/              metrik & analisis otomatis, benchmark (NumPy), grafik (Matplotlib)
data/                   solo_map.json.gz (jalan + taman/sungai OSM), landmark, skenario lalu lintas (nonaktif)
tools/                  build_map_data.py (unduh ulang data dari OSM)
tests/                  pytest
                        (tools/ juga berisi script profiling & regresi)
```

**Arsitektur:**
- Algoritma tidak menyentuh UI. Mereka hanya menghasilkan daftar `StepEvent`, lalu `SimulationController`
  memutarnya ke `MapView`.
- Algoritma, perbandingan, dan benchmark berjalan di `QThreadPool` pada salinan graf, jadi UI tetap responsif.
- Supaya ribuan jalan tetap ringan digambar, jalan dikelompokkan per sel spasial. Lapisan eksplorasi memakai
  pengelompokan yang sama, dan hanya sel yang berubah yang digambar ulang.

## Profiling & performa

Semua optimasi diukur dulu, dan dicek tidak mengubah hasil penelitian. Script-nya bisa dijalankan ulang:

```bash
python tools/profile_app.py after            # RAM per tahap, waktu algoritma, render, CPU -> tools/profile_after.json
python tools/profile_render.py               # biaya repaint per lapisan peta + prototipe OpenGL
python tools/profile_gpu.py raster|opengl    # langkah animasi/detik & CPU, raster vs GPU
python tools/regression_snapshot.py check    # 56 kasus: rute, biaya, visited, explored, cadangan, urutan langkah
```

Script profiling memakai `psutil` (alat pengembang, bukan dependensi aplikasi).

Hasil (rute Stasiun Balapan → Keraton, mode dua arah; `tools/profile_before.json` vs `profile_after.json`).
Angka ini diukur saat peta hanya berisi Kota Surakarta (sebelum ditambah koridor Klaten), jadi belum mewakili
ukuran peta sekarang.

| Metrik | Sebelum | Sesudah |
|---|---|---|
| RAM idle | 269 MB | 161 MB (−40%) |
| RAM puncak | 313 MB | 197 MB (−37%) |
| RAM setelah 20 pencarian + reset | 284 MB | 178 MB |
| Repaint penuh peta (idle) | 148 ms | 6 ms |
| Langkah animasi tercapai (default, 3 dtk) | 575 | 830 |
| Animasi kecepatan maks | 698 langkah/dtk | 1.701 langkah/dtk |
| Backtracking (murni) | 424 ms | 257 ms |
| BFS / Greedy / Dijkstra (murni, dua arah) | 13 / 24 / 17 ms | 7 / 17 / 13 ms |
| Hasil & jumlah event | — | identik 56/56 kasus |

Yang diubah dan alasannya:
- **Peta statis di `drawBackground` + `CacheBackground`.** Jalan, area, dan sungai tidak berubah selama animasi,
  jadi Qt cukup menyimpan satu pixmap seukuran viewport. Path per sel dipakai bersama untuk garis tepi dan isi.
- **Glow eksplorasi dihapus** (glow tetap ada di rute akhir), karena menambah sekitar 155 ms per frame.
- **JSON mentah dilepas** setelah graf dibangun (sebelumnya sekitar 21 MB objek Python tersimpan selamanya);
  `Node`/`Edge` memakai `__slots__`.
- **matplotlib dan numpy baru dimuat saat benchmark** (sekitar 50 MB).
- **Compare All tanpa merekam langkah animasi**, karena rutenya tidak diputar. Sebelumnya Backtracking menyimpan 300 ribu event percuma.
- **Daftar ruas masuk di-cache di `Graph`** (sebelumnya dibangun ulang tiap pencarian dua arah, 35–50% waktunya).
  Daftar cabang yang sudah diurutkan di-cache per persimpangan selama satu pencarian Backtracking. Urutan dan hasilnya identik.

**GPU (OpenGL), tidak dipakai.** Viewport `QOpenGLWidget` ber-MSAA mencapai 1.959 langkah/detik, hanya
sekitar 15% lebih cepat dari raster yang sudah dioptimasi (1.701), tetapi RAM naik dari 202 menjadi 463 MB.
Algoritma graf tetap di CPU: Dijkstra dan Backtracking bersifat sekuensial, grafnya kecil (puluhan ribu ruas, milidetik sampai beberapa detik),
dan biaya transfer ke GPU tidak sebanding.

## Batasan

- **Kecepatan jalan** masih asumsi per kelas jalan, bukan data lalu lintas nyata.
- **Animasi panjang:** Backtracking bisa menghasilkan lebih dari 300 ribu langkah. Yang dipotong hanya rekaman
  animasinya (UI menandai "dipotong"), perhitungan algoritmanya tetap utuh. Dijkstra satu arah menghasilkan puluhan ribu langkah. Gunakan slider kecepatan atau tombol **Akhir**.
- **Batalkan = hasil diabaikan:** thread Python tidak bisa dihentikan paksa, jadi perhitungan yang dibatalkan
  tetap selesai di latar belakang (paling lama beberapa detik) lalu hasilnya dibuang.
- **Benchmark bisa lama:** untuk skenario jauh, satu run Backtracking ±9 detik (menyentuh batas 3 juta kunjungan),
  jadi benchmark 100× bisa makan waktu sekitar 15 menit.
- **Kecepatan Backtracking bergantung pada jalan tercepat di peta:** batas bawahnya memakai kecepatan maksimum
  (tol 80 km/jam), sehingga pemangkasan lebih longgar dibanding saat peta hanya berisi Solo.
- **Persimpangan tanpa nama** di OSM tampil sebagai `Persimpangan #ID`.
- **Cakupan:** Solo dan Klaten detail; koridor di antaranya hanya jalan utama, jadi titik di
  pedesaan koridor menempel ke jalan utama terdekat. Untuk wilayah yang jauh lebih luas, data perlu dipecah
  per wilayah dan dimuat saat dibutuhkan.
- **Label landmark** saling tumpuk saat peta diperkecil sampai terlihat seluruh koridor.

Data peta © OpenStreetMap contributors (ODbL).

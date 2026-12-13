# Knapsack Planner - Proyek Kelompok Strategi Algoritma

Perencana Anggaran Knapsack (0/1). Isi saat ini:

| Bagian | Penanggung jawab | File |
|---|---|---|
| Brute Force, generator data, CSV, dataset | Anggota 1 - Adi Saputra | `algorithms/brute_force.py`, `data/*` |
| Greedy, DP 0/1 Knapsack, kasus Greedy gagal | Anggota 2 - Adi Saputra | `algorithms/greedy.py`, `algorithms/dp.py`, `algorithms/greedy_failure.py`, `algorithms/common.py` |
| Backtracking, Branch and Bound | Anggota 3 - Muhammad Faisal Annaafi | `algorithms/backtracking.py`, `algorithms/branch_and_bound.py`, `algorithms/limits.py`, `tests/test_anggota3.py` |
| Benchmark dan grafik | Anggota 4 - Bg Dwi A | `benchmark/runner.py`, `benchmark/grafik.py`, `benchmark/hasil/*`, `tests/test_benchmark.py` |
| UI, integrasi, pengujian | Anggota 5 - Nabil Putra Hudaya | `ui/app.py`, `main.py`, `tests/test_algorithms.py`, `tests/test_ui.py` |
| Draf laporan Anggota 3 dan 4 | - | `docs/draf_anggota3_backtracking_bnb.md`, `docs/draf_anggota4_hasil_eksperimen.md` |
| Penggabungan (perbandingan semua algoritma) | - | `main.py`, `tests/test_main.py` |

## Instalasi dan menjalankan
Butuh Python 3.10 atau lebih baru.
```
git clone https://github.com/adishptra113/Tugas_Projek_SA_Kelompok_05.git
cd Tugas_Projek_SA_Kelompok_05
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # Linux / macOS
pip install -r requirements.txt
python main.py --ui               # antarmuka web di http://localhost:8501
python main.py                    # perbandingan di terminal
python -m pytest -q               # pengujian
```

Di antarmuka web: pilih sumber data (studi kasus, contoh kecil, acak, atau CSV), ubah tabel bila perlu,
isi anggaran, centang algoritma, lalu tekan **Hitung rencana**. Satuan anggaran harus sama dengan kolom
biaya. Data studi kasus memakai ribuan rupiah (15000 berarti Rp15.000.000).

## Antarmuka (disepakati kelompok)
```python
solve(items, budget) -> (selected_items, total_value, total_cost, nodes_visited)
# items = [{"name": str, "cost": int, "value": int}, ...]
```

## Arti `nodes_visited` per algoritma
| Algoritma | Arti |
|---|---|
| Brute Force | jumlah subset diperiksa = 2^n |
| Greedy | jumlah item diperiksa = n |
| DP | jumlah sel tabel = n x (budget + 1) |
| Backtracking | jumlah node pohon keputusan yang dikunjungi (akar termasuk). Cabang "ambil" yang melebihi anggaran dipangkas sebelum dikunjungi. Pohon penuh = 2^(n+1) - 1 node |
| Branch and Bound | jumlah node yang dikunjungi (termasuk node yang langsung dipangkas oleh batas atas). Definisi sama dengan Backtracking, jadi keduanya sebanding |

## Aturan tie-break kelompok
Nilai total terbesar, lalu biaya total terkecil. Bila ada beberapa subset berbeda dengan
nilai DAN biaya yang sama, algoritma bebas memilih salah satu. Karena itu untuk
membandingkan algoritma optimal, bandingkan **nilai dan biaya**, bukan himpunan itemnya.

## Greedy (Anggota 2)
- Urut rasio nilai/biaya terbesar (pecahan eksak), ambil yang muat, lewati yang tidak muat.
- Item bernilai 0 tidak dipilih; item berbiaya 0 diambil lebih dulu.
- Tidak selalu optimal. Contoh: `algorithms/greedy_failure.py` (`CONTOH_KASUS`, `jalankan_contoh()`),
  dan `statistik_greedy(n, trials, seed)` untuk menghitung seberapa sering Greedy optimal
  pada data acak (bahan grafik laporan).

## DP 0/1 Knapsack (Anggota 2)
- Tabel biaya tepat `dp[i][c]`, penelusuran balik untuk item terpilih, O(n x W).
- `build_table(items, budget)` mengembalikan tabel untuk divisualisasikan.
- Memori dibatasi `max_cells` (20 juta sel). Bila anggaran sangat besar, ubah satuan (mis. ribuan rupiah).

## Backtracking dan Branch and Bound (Anggota 3)
- Pohon keputusan ambil / tidak ambil. Backtracking hanya memangkas cabang yang melebihi anggaran
  (urutan item sesuai input). Branch and Bound mengurutkan item menurut rasio nilai/biaya, memangkas
  dengan batas atas knapsack pecahan (dibulatkan ke bawah, aritmetika bilangan bulat), dan menjelajah
  cabang "ambil" lebih dulu.
- Keduanya optimal dan mengikuti tie-break kelompok (nilai terbesar, lalu biaya terkecil).
- Parameter opsional `max_nodes`: bila node melewati batas, `NodeLimitExceeded` dilempar
  (`algorithms/limits.py`). `main.py` dan benchmark memakainya agar Backtracking tidak menggantung
  pada n besar; tanpa parameter ini algoritma berjalan sampai selesai.

## Benchmark dan grafik (Anggota 4)
```
pip install -r requirements.txt
python -m benchmark.runner                 # eksperimen lengkap (+- 1,5 menit) -> benchmark/hasil/
python -m benchmark.runner --cepat         # versi singkat untuk uji coba
python -m benchmark.runner --n 10 20 30 --repeats 3 --out hasil_saya
```
Keluaran di `benchmark/hasil/`: `hasil_mentah.csv`, `ringkasan.csv`, `perbandingan_nilai.csv`,
`batas_brute_force.csv`, `pemangkasan_bt_vs_bnb.csv`, dan lima grafik `grafik_*.png`.
Opsi lain: `--ratio`, `--seed`, `--node-limit`, `--bf-max-n`, `--batas-detik`, `--no-plot`.
Metodologi dan analisis ada di `docs/draf_anggota4_hasil_eksperimen.md`.

## Contoh pakai
```python
from algorithms import brute_force, greedy, dp
from data.generator import generate_instance

items, budget = generate_instance(15, seed=42, ratio=0.5)
for modul in (brute_force, greedy, dp):
    selected, value, cost, nodes = modul.solve(items, budget)
    print(modul.__name__, value, cost, nodes)
```

## Menjalankan perbandingan semua algoritma
```
python main.py                                   # data acak n=15
python main.py --n 22 --seed 5 --ratio 0.4
python main.py --csv data/studi_kasus_kegiatan_kampus.csv --budget 15000 --detail
```
`main.py` otomatis memuat semua algoritma yang ada di folder `algorithms/`
(brute_force, greedy, dp, backtracking, branch_and_bound). Backtracking / B&B dilewati bila
node melewati `BATAS_NODE` (5 juta), Brute Force dilewati bila n > 25, dan DP dilewati bila
tabelnya melebihi 20 juta sel.

## Menjalankan pengujian
```
pip install pytest
python -m pytest -q
```

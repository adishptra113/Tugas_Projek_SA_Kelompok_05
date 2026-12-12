# Draf Laporan - Hasil Eksperimen dan Analisis Perbandingan (Anggota 4)

> Draf bab hasil eksperimen. Semua angka dapat direproduksi dengan `python -m benchmark.runner`
> dan berasal dari `benchmark/hasil/*.csv`. Waktu absolut bergantung pada mesin; yang penting adalah
> pola pertumbuhannya.

## 1. Metodologi

- **Algoritma**: Brute Force, Greedy, DP 0/1 Knapsack, Backtracking, Branch and Bound, semuanya
  lewat antarmuka `solve(items, budget) -> (selected, value, cost, nodes_visited)`.
- **Data**: acak dari `data/generator.py` (biaya 1-100, nilai 1-200), anggaran = 50% dari total biaya.
  Untuk tiap n dibuat 5 instance (seed 2024-2028). Setiap algoritma dijalankan pada instance yang sama.
- **n yang diuji**: 10, 15, 20, 25, 30, 50, 100.
- **Waktu**: `time.perf_counter`. Pemanggilan yang sangat cepat diulang dalam satu pengukuran lalu
  dibagi jumlah ulangan agar tidak tenggelam dalam derau timer. Hasil = rata-rata antar instance.
- **Memori**: `tracemalloc` (puncak memori tambahan selama `solve`), diukur terpisah dari waktu karena
  tracemalloc memperlambat program sekitar 10x. Diukur pada 2 instance pertama, dan dilewati bila satu
  panggilan > 2 detik (Brute Force n=25).
- **Batas**: Brute Force dilewati untuk n > 25. Backtracking dan B&B dihentikan bila node > 5.000.000
  (status **DNF** = did not finish). Waktu DNF yang dicatat adalah waktu sampai dihentikan, jadi hanya
  batas bawah waktu sebenarnya.
- **Kebenaran**: DP menjadi acuan. Program benchmark berhenti dengan error bila ada algoritma yang
  seharusnya optimal tetapi nilainya berbeda dari DP. Hasilnya: tidak ada satu pun pelanggaran.
- **Lingkungan**: Python 3.12, satu proses, tanpa paralelisme.

## 2. Waktu eksekusi

Rata-rata 5 instance, dalam milidetik (`grafik_waktu_vs_n.png`, sumbu y skala log).

| n | Brute Force | Greedy | DP | Backtracking | Branch and Bound |
|---:|---:|---:|---:|---:|---:|
| 10 | 0,154 | 0,026 | 0,076 | 0,152 | 0,039 |
| 15 | 5,06 | 0,039 | 0,225 | 4,65 | 0,056 |
| 20 | 159 | 0,055 | 0,470 | 139 | 0,088 |
| 25 | 5.099 | 0,074 | 0,817 | DNF (> 0,6 s, > 5 jt node) | 0,116 |
| 30 | dilewati | 0,090 | 1,25 | DNF | 0,154 |
| 50 | dilewati | 0,154 | 3,37 | DNF | 0,276 |
| 100 | dilewati | 0,341 | 14,5 | DNF | 0,697 |

## 3. Penggunaan memori

Puncak memori tambahan, KiB (`grafik_memori_vs_n.png`).

| n | Brute Force | Greedy | DP | Backtracking | Branch and Bound |
|---:|---:|---:|---:|---:|---:|
| 10 | 0,6 | 1,4 | 31,7 | 1,5 | 2,0 |
| 20 | 0,8 | 2,5 | 188 | 2,0 | 3,2 |
| 30 | - | 3,7 | 436 | - | 4,3 |
| 50 | - | 5,9 | 1.259 | - | 6,4 |
| 100 | - | 11,7 | 5.276 | - | 12,1 |

("-" = tidak diukur: dilewati atau tidak selesai.) Memori DP tumbuh seiring tabel n x W (W sekitar
25n pada data ini, jadi kira-kira kuadratik terhadap n). Algoritma lain hanya O(n).

## 4. Kualitas solusi (nilai total)

Rata-rata nilai dan persentase terhadap DP (`perbandingan_nilai.csv`, `jumlah_optimal` = berapa dari 5 instance optimal).

| n | Optimum (DP) | Greedy | Greedy % optimum | Greedy optimal pada |
|---:|---:|---:|---:|---:|
| 10 | 768,0 | 764,8 | 99,62% | 3 / 5 |
| 15 | 1.201,0 | 1.201,0 | 100% | 5 / 5 |
| 20 | 1.619,2 | 1.607,2 | 99,26% | 1 / 5 |
| 25 | 2.061,8 | 2.040,8 | 99,05% | 2 / 5 |
| 30 | 2.550,6 | 2.539,0 | 99,55% | 1 / 5 |
| 50 | 4.177,6 | 4.170,4 | 99,83% | 3 / 5 |
| 100 | 8.357,4 | 8.349,8 | 99,91% | 0 / 5 |

Brute Force, DP, Backtracking, dan Branch and Bound menghasilkan nilai dan biaya yang identik pada semua instance
yang berhasil mereka selesaikan (100% optimal). Greedy selalu di bawah atau sama dengan optimum, dengan selisih
sekitar 0,1%-1% pada data ini, tetapi sering tidak tepat optimal (hanya 15 dari 35 instance).

## 5. Jumlah node / langkah

`nodes_visited` rata-rata (`grafik_node_vs_n.png`). Arti kolom berbeda per algoritma (lihat README), jadi
bandingkan tren pertumbuhannya, bukan angka mentahnya.

| n | Brute Force (2^n) | Greedy (n) | DP (n x (W+1)) | Backtracking | Branch and Bound |
|---:|---:|---:|---:|---:|---:|
| 10 | 1.024 | 10 | 2.726 | 1.227 | 27 |
| 20 | 1.048.576 | 20 | 10.568 | 1.190.016 | 61 |
| 25 | 33.554.432 | 25 | 16.700 | DNF | 81 |
| 50 | - | 50 | 68.180 | DNF | 188 |
| 100 | - | 100 | 263.520 | DNF | 380 |

## 6. Batas n ketika Brute Force tidak lagi praktis

Brute Force diukur pada n = 10, 11, ... sampai rata-rata waktunya melewati 1 detik
(`batas_brute_force.csv`, `grafik_batas_brute_force.png`):

| n | 20 | 21 | 22 | **23** |
|---|---:|---:|---:|---:|
| Waktu (detik) | 0,167 | 0,331 | 0,673 | **1,201** |

- **Batas praktis (ambang 1 detik): n = 22 masih praktis, n = 23 sudah tidak.** Waktu menjadi dua kali
  lipat untuk setiap tambahan satu item, sesuai 2^n. Pada n = 25 sudah sekitar 5 detik per instance.
- Perkiraan (ekstrapolasi, bukan hasil pengukuran): n = 30 sekitar 154 detik (2,6 menit);
  n = 40 sekitar 1,6 x 10^5 detik (sekitar 1,8 hari); n = 50 sekitar 1,6 x 10^8 detik (sekitar 5 tahun);
  n = 100 tidak terbayangkan (sekitar 10^23 detik).
- Ambang "praktis" adalah pilihan kita (1 detik, interaktif). Dengan ambang 10 detik batasnya hanya
  bergeser sekitar 4 item (perkiraan: n = 26 sekitar 9,6 detik, n = 27 sudah melewati 10 detik),
  karena pertumbuhan eksponensial.

## 7. Analisis perbandingan antar algoritma

1. **Brute Force dan Backtracking tumbuh eksponensial dan hampir sama cepat.** Pemangkasan anggaran
   saja hanya membuang sekitar 40% node, sehingga Backtracking tidak selesai pada n >= 25 di batas 5 juta node.
   (Di n = 24 pada eksperimen pemangkasan, ia mengunjungi rata-rata 19,1 juta node dalam sekitar 2,2 detik.)
2. **Branch and Bound adalah yang tercepat di antara algoritma yang optimal secara umum**: 0,70 ms pada
   n = 100, sekitar 20 kali lebih cepat dari DP (14,5 ms), dengan memori sekitar 12 KiB vs sekitar 5,3 MB
   milik DP. Greedy hanya sekitar 2 kali lebih cepat dari B&B tetapi tidak menjamin optimal.
3. **DP stabil dan polinomial terhadap n untuk W tertentu** (O(n x W)), tetapi bergantung pada nilai anggaran.
   Pada data ini W sekitar 25n sehingga tabelnya kecil. Bila biaya berupa rupiah penuh (jutaan), tabel
   n x W menjadi tidak muat (kode DP membatasi 20 juta sel), sedangkan B&B tidak terpengaruh. Ini penalaran dari
   kompleksitas, bukan hasil pengukuran kita.
4. **Greedy** paling cepat dan paling hemat, tetapi bukan jaminan optimal: 99,0%-99,9% dari optimum pada data
   acak ini, dan hanya 15 dari 35 instance tepat optimal.
5. **Rekomendasi**: data kecil (n <= 20) semuanya cukup; n besar dengan anggaran kecil-sedang pilih DP atau B&B;
   bila dibutuhkan jawaban kasar secepat mungkin pilih Greedy; hindari Brute Force dan Backtracking untuk n > 22.

## 8. Keterbatasan

- Satu mesin dan satu implementasi Python; waktu absolut akan berbeda di komputer lain.
- Hanya 5 instance per n, dengan data acak yang tidak berkorelasi. Untuk data yang sangat berkorelasi B&B bisa
  lebih banyak mengunjungi node (lihat catatan di draf Anggota 3). Menambah `--repeats` dan variasi `--ratio`
  (mis. 0.2 dan 0.8) akan memperkuat kesimpulan.
- Waktu DNF hanya batas bawah. Memori Brute Force n=25 dan Backtracking pada n >= 25 tidak diukur.
- Batas 5 juta node dan ambang praktis 1 detik adalah parameter yang dipilih (`--node-limit`, `--batas-detik`).

## 9. Berkas pendukung

`benchmark/hasil/`: `hasil_mentah.csv`, `ringkasan.csv`, `perbandingan_nilai.csv`, `batas_brute_force.csv`,
`pemangkasan_bt_vs_bnb.csv`, `grafik_waktu_vs_n.png`, `grafik_memori_vs_n.png`, `grafik_node_vs_n.png`,
`grafik_batas_brute_force.png`, `grafik_pemangkasan_bt_vs_bnb.png`.

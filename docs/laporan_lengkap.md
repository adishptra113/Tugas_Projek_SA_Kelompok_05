# Pendahuluan

Organisasi kampus sering memiliki lebih banyak usulan kegiatan daripada yang dapat didanai. Memilih kegiatan secara intuitif berisiko menghasilkan rencana dengan manfaat yang tidak maksimal. Persoalan ini dapat dimodelkan sebagai 0/1 Knapsack: setiap kegiatan memiliki biaya dan nilai manfaat, lalu dipilih utuh atau tidak sama sekali agar total nilai maksimum tanpa melebihi anggaran.

Proyek ini membangun program Perencana Anggaran dengan lima pendekatan, yaitu Brute Force, Greedy, Dynamic Programming, Backtracking, dan Branch and Bound. Tujuannya membandingkan kualitas solusi, waktu eksekusi, penggunaan memori, dan jumlah langkah tiap algoritma.

# Latar Belakang dan Deskripsi Dataset

Jumlah kemungkinan pilihan untuk n kegiatan adalah 2^n. Untuk 15 kegiatan terdapat 32.768 kombinasi, dan jumlahnya berlipat dua setiap kali bertambah satu kegiatan. Karena itu diperlukan pembandingan strategi yang lebih efisien.

Setiap item memiliki tiga kolom: `name`, `cost`, dan `value`. Kedua angka berupa bilangan bulat tidak negatif. Data studi kasus berisi 15 kegiatan kampus, dengan biaya dalam ribuan rupiah, nilai berupa skor manfaat, dan anggaran 15.000 (Rp15.000.000).

| Kegiatan | Biaya (ribu Rp) | Nilai |
|---|---:|---:|
| Seminar Nasional | 4.500 | 90 |
| Workshop Coding | 2.500 | 70 |
| Lomba Futsal Antar Fakultas | 3.500 | 60 |
| Bakti Sosial Desa | 3.000 | 75 |
| Pelatihan Kepemimpinan | 2.000 | 65 |
| Pameran Karya Mahasiswa | 3.800 | 55 |
| Kunjungan Industri | 5.000 | 80 |
| Donor Darah | 1.000 | 45 |
| Bazar Kewirausahaan | 2.800 | 50 |
| Kajian Rutin Bulanan | 1.200 | 40 |
| Penghijauan Kampus | 1.500 | 42 |
| Malam Keakraban | 2.200 | 35 |
| Lomba Debat | 2.600 | 58 |
| Pelatihan Desain Grafis | 1.800 | 48 |
| Studi Banding | 6.000 | 85 |

Untuk eksperimen digunakan data acak dari `data/generator.py` (biaya 1-100, nilai 1-200) dengan seed tetap agar hasil dapat diulang.

# Greedy dan DP beserta Analisis Kompleksitas

## Greedy

Item diurutkan dari rasio nilai/biaya terbesar, lalu diambil selama masih muat. Item yang tidak muat dilewati. Pengurutan membutuhkan O(n log n) dan pemindaian O(n), sehingga waktu totalnya O(n log n) dengan ruang tambahan O(n). Greedy tidak menjamin solusi optimal.

## Dynamic Programming

`dp[i][c]` menyatakan nilai terbesar dari i item pertama dengan total biaya tepat c:

    dp[i][c] = max(dp[i-1][c], dp[i-1][c - cost_i] + value_i)

Pilihan kedua berlaku bila c >= cost_i dan keadaan sebelumnya dapat dicapai. Jawabannya adalah nilai terbesar pada baris terakhir, dengan biaya terkecil bila seri. Item terpilih diperoleh melalui penelusuran balik. Waktu dan ruang sama-sama O(n x W), dengan W adalah anggaran. Kompleksitas ini pseudo-polinomial, sehingga tabel membesar mengikuti besar anggaran.

# Contoh Kasus Greedy Tidak Optimal

Anggaran 50:

| Item | Biaya | Nilai | Rasio |
|---|---:|---:|---:|
| A | 10 | 60 | 6 |
| B | 20 | 100 | 5 |
| C | 30 | 120 | 4 |

Greedy mengambil A lalu B (biaya 30, nilai 160), sehingga C tidak muat. Solusi optimal adalah B dan C (biaya 50, nilai 220).

Pada studi kasus kampus, Greedy memperoleh nilai 385 (biaya 13.000), sedangkan DP memperoleh 405 (biaya 15.000).

# Backtracking dan Branch and Bound

## 1. Pohon keputusan

Untuk n item, setiap item punya dua keputusan: **ambil** atau **tidak ambil**. Ini membentuk pohon
biner sedalam n. Pohon penuh berisi 2^(n+1) - 1 node, dan tiap daun adalah satu subset
(sama seperti Brute Force). Node pada level i menyimpan keputusan untuk i item pertama, biaya
sementara, dan nilai sementara.

## 2. Backtracking

**Ide.** Telusuri pohon secara DFS. Sebelum masuk ke cabang "ambil", periksa apakah biaya sementara
ditambah biaya item masih <= anggaran. Bila tidak, cabang itu (beserta seluruh subpohonnya) dibuang
dan penelusuran kembali (*backtrack*). Di daun, bandingkan dengan solusi terbaik.

```
BT(i, biaya, nilai):
    node++
    jika i = n: perbarui terbaik (nilai terbesar, lalu biaya terkecil); kembali
    BT(i+1, biaya, nilai)                              # tidak ambil
    jika biaya + c[i] <= anggaran:                     # pemangkasan kelayakan
        BT(i+1, biaya + c[i], nilai + v[i])            # ambil
```

Satu-satunya pemangkasan adalah kelayakan anggaran. Selama anggaran belum "penuh", hampir semua
cabang tetap dijelajahi, jadi Backtracking tidak jauh lebih baik dari Brute Force.

## 3. Branch and Bound

**Ide.** Pohon dan pemangkasan kelayakan sama, ditambah **batas atas** di setiap node. Item
diurutkan menurut rasio nilai/biaya terbesar. Untuk node pada level i dengan sisa anggaran R,
batas atas dihitung dengan *fractional knapsack*: ambil item i, i+1, ... secara utuh selama muat,
lalu ambil **sebagian** dari item pertama yang tidak muat. Knapsack pecahan melonggarkan aturan 0/1,
sehingga nilainya tidak mungkin lebih kecil dari optimum 0/1 pada subpohon itu, dan nilai yang
sebenarnya bilangan bulat sehingga bagian pecahan boleh dibulatkan ke bawah.

```
UB(i, sisa, nilai):
    untuk k = i .. n-1:
        jika c[k] <= sisa: sisa -= c[k]; nilai += v[k]
        selain itu: nilai += floor(sisa * v[k] / c[k]); berhenti
    kembali nilai

BB(i, biaya, nilai):
    node++
    perbarui terbaik bila (nilai, -biaya) lebih baik        # subset parsial juga layak
    jika i = n: kembali
    jika UB(i, anggaran-biaya, nilai) < terbaik.nilai
       atau (UB = terbaik.nilai dan biaya >= terbaik.biaya): kembali    # PANGKAS
    jika biaya + c[i] <= anggaran: BB(i+1, biaya + c[i], nilai + v[i])  # ambil dulu
    BB(i+1, biaya, nilai)                                               # tidak ambil
```

Detail implementasi: item bernilai 0 dibuang di awal; urutan rasio memakai `Fraction` (eksak);
cabang "ambil" dijelajahi lebih dulu agar solusi bagus cepat ditemukan dan batas makin efektif.
Pemangkasan dengan syarat `UB = terbaik.nilai dan biaya >= terbaik.biaya` dipakai agar hasil tetap
mengikuti tie-break kelompok (nilai terbesar, lalu biaya terkecil).

**Mengapa benar.** Node dipangkas hanya bila batas atasnya tidak dapat melampaui (atau, bila seri,
tidak dapat memperbaiki biaya dari) solusi terbaik yang sudah ada. Jadi tidak ada solusi yang
lebih baik yang ikut terbuang. Hasil keduanya identik (nilai dan biaya) dengan DP dan Brute Force
pada ribuan kasus uji di `tests/test_anggota3.py` (termasuk uji ekshaustif untuk semua instance kecil) dan pada seluruh eksperimen benchmark.

## 4. Definisi `nodes_visited`

Jumlah node pohon keputusan yang **dikunjungi** (dipanggil), termasuk akar. Cabang "ambil" yang
melebihi anggaran dipangkas sebelum dikunjungi sehingga tidak dihitung. Pada Branch and Bound, node
yang dikunjungi lalu langsung dipangkas oleh batas atas tetap dihitung. Definisi ini sama untuk
keduanya, sehingga angkanya sebanding. Pohon penuh = 2^(n+1) - 1 node.

## 5. Perbandingan efektivitas pemangkasan

Data acak (biaya 1-100, nilai 1-200, anggaran = 50% total biaya), rata-rata 5 instance.
Tabel lengkap: `benchmark/hasil/pemangkasan_bt_vs_bnb.csv`.

| n | Pohon penuh | Node Backtracking | Node B&B | Terpangkas BT | Terpangkas B&B | BT / B&B |
|---|---:|---:|---:|---:|---:|---:|
| 8 | 511 | 318 | 15,6 | 37,8% | 96,9% | 20x |
| 12 | 8.191 | 4.739 | 29,0 | 42,1% | 99,65% | 163x |
| 16 | 131.071 | 78.777 | 37,4 | 39,9% | 99,97% | 2.106x |
| 20 | 2.097.151 | 1.190.016 | 61,4 | 43,3% | 99,997% | 19.381x |
| 24 | 33.554.431 | 19.100.871 | 63,4 | 43,1% | 99,9998% | 301.276x |

Temuan:
1. **Backtracking hanya membuang sekitar 40-43% node** pada pengaturan ini, dan persentasenya hampir
   tidak berubah ketika n naik. Jumlah node tetap tumbuh sekitar 2x tiap penambahan satu item,
   sehingga waktunya hampir sama dengan Brute Force (n=20: 139 ms vs 159 ms).
2. **Branch and Bound membuang 97% sampai lebih dari 99,999% node.** Pada n=24 ia hanya mengunjungi
   sekitar 63 node dari 33,5 juta. Jumlah nodenya tumbuh pelan (sekitar 380 pada n=100), bukan eksponensial.
3. Selisihnya karena Backtracking hanya "tahu" kapan sebuah cabang **tidak boleh** (melebihi anggaran),
   sedangkan B&B "tahu" kapan sebuah cabang **tidak mungkin lebih baik** dari solusi yang sudah ada.
   Syarat kedua jauh lebih sering terpenuhi.
4. Biaya per node B&B lebih besar (menghitung batas atas O(n) dan memerlukan pengurutan awal
   O(n log n)), tetapi jumlah node yang berkurang puluhan ribu kali lipat membuat total waktunya
   jauh lebih kecil.

## 6. Analisis kompleksitas

| | Backtracking | Branch and Bound |
|---|---|---|
| Waktu, kasus terburuk | O(2^n): T(n) = 2T(n-1) + O(1) | O(n . 2^n): batas O(n) di tiap node, node masih bisa O(2^n) |
| Waktu, praktik (data acak di eksperimen ini) | sekitar 0,57 x 2^(n+1) node | puluhan sampai ratusan node untuk n <= 100 |
| Ruang | O(n) (kedalaman rekursi) | O(n) |
| Prasyarat | tidak ada | pengurutan awal O(n log n) |

Catatan kejujuran untuk presentasi: kasus terburuk B&B tetap eksponensial. Efektivitasnya bergantung
pada seberapa dekat batas atas fraksional dengan optimum 0/1. Pada uji tambahan (tidak termasuk di
CSV) data yang sangat berkorelasi (nilai = biaya + 10, anggaran 50%) menaikkan node B&B menjadi sekitar
10^3-10^5 pada n = 20-50, masih jauh dari 2^n, tetapi lebih banyak daripada data acak biasa.

## 7. Backtracking vs B&B vs algoritma lain (ringkas)

- **Backtracking**: optimal, sederhana, tetapi praktis tidak lebih baik dari Brute Force di sini
  (tidak selesai dalam 5 juta node pada n >= 25).
- **Branch and Bound**: optimal dan cepat, tidak bergantung pada nilai anggaran (DP bergantung pada
  W, karena tabelnya n x W). Memori hanya O(n): sekitar 12 KiB pada n=100, dibanding sekitar 5,3 MB untuk tabel DP.
- Kapan memilih: anggaran bernilai sangat besar (mis. rupiah penuh) membuat tabel DP tidak muat,
  sedangkan B&B tidak terpengaruh. Bila anggaran kecil dan n besar, DP memberi jaminan waktu O(n . W).

# Hasil Eksperimen dan Analisis Perbandingan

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

# Kesimpulan

Kelima pendekatan 0/1 Knapsack telah diimplementasikan dengan antarmuka fungsi yang sama dan digabung
dalam satu program (terminal dan web). Dari pengujian dan eksperimen kelompok:

1. Brute Force, DP, Backtracking, dan Branch and Bound menghasilkan nilai dan biaya yang sama pada
   setiap instance yang berhasil diselesaikan.
2. Greedy cepat tetapi tidak menjamin optimal. Pada eksperimen benchmark ia tepat optimal pada
   15 dari 35 instance.
3. Brute Force tumbuh sebanding 2^n. Dengan ambang 1 detik, n = 22 masih praktis dan n = 23 tidak
   (bergantung pada mesin).
4. Pada data acak benchmark dengan n = 100, rata-rata waktu Branch and Bound sekitar 0,70 ms dan DP
   sekitar 14,5 ms. Hasil ini belum tentu berlaku untuk data yang sangat berkorelasi.
5. DP bergantung pada besar anggaran (O(n x W)). Anggaran dalam rupiah penuh dapat melebihi batas
   tabel, sehingga satuan perlu diperkecil, misalnya ke ribuan.

Saran pengembangan: menguji data berkorelasi dan variasi rasio anggaran, serta menambahkan
visualisasi tabel DP di antarmuka.

# Pembagian Kerja

Karena dua anggota berhalangan hadir, tugas dibagi kepada anggota lain.

| Bagian | Dikerjakan oleh |
|---|---|
| Brute Force, generator data, dataset | Adi Saputra |
| Greedy dan DP | Adi Saputra |
| Backtracking dan Branch and Bound | Muhammad Faisal Annaafi |
| Benchmark dan grafik | Bg Dwi A |
| UI, integrasi, pengujian | Nabil Putra Hudaya |


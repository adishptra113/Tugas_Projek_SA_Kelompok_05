# Draf Laporan - Backtracking dan Branch and Bound (Anggota 3)

> Draf untuk bagian laporan/presentasi Anggota 3. Angka berasal dari `benchmark/hasil/` (lihat
> `docs/draf_anggota4_hasil_eksperimen.md` untuk metodologi). Silakan disunting gaya bahasanya.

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

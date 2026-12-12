# Kesimpulan dan Panduan Demo (Anggota 5)

## Kesimpulan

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

## Panduan demo

1. Jalankan `python main.py --ui`.
2. Studi kasus kegiatan kampus, anggaran 15000, tekan **Hitung rencana**. Tunjukkan rencana yang
   disarankan (total nilai 405) lalu tabel perbandingan.
3. Sumber data **Unggah CSV** dengan isi di bawah dan anggaran 50. Greedy mendapat 160, optimal 220.

       name,cost,value
       A,10,60
       B,20,100
       C,30,120

4. Data acak dengan jumlah item 30. Brute Force dilewati dan Backtracking berhenti di batas node,
   sementara DP dan Branch and Bound selesai.
5. Kosongkan semua centang algoritma untuk menunjukkan penanganan input yang belum lengkap.
6. Jalankan `python -m pytest -q`.

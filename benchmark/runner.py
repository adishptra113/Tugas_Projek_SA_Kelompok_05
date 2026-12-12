"""Modul benchmark (Anggota 4): waktu eksekusi (perf_counter) dan memori (tracemalloc).

Membandingkan lima algoritma pada data acak yang SAMA untuk berbagai ukuran n:
Brute Force, Greedy, DP 0/1 Knapsack, Backtracking, Branch and Bound.
Semua dipanggil lewat antarmuka kelompok:
    solve(items, budget) -> (selected_items, total_value, total_cost, nodes_visited)

Cara pakai (dari folder utama repo):
    python -m benchmark.runner                       # eksperimen lengkap -> benchmark/hasil/
    python -m benchmark.runner --n 10 20 30 --repeats 3
    python -m benchmark.runner --cepat               # versi singkat (beberapa detik)

Metodologi:
  * Untuk tiap n dibuat `repeats` instance acak (seed berbeda: seed, seed+1, ...), anggaran =
    ratio x total biaya. Hasil dirata-ratakan antar instance.
  * Waktu: time.perf_counter. Instance yang sangat cepat dijalankan berulang dalam satu pengukuran
    lalu dibagi (agar tidak tenggelam dalam derau timer). Memori diukur TERPISAH dari waktu
    (tracemalloc memperlambat program): puncak memori tambahan selama solve(), dalam KiB.
  * Brute Force dilewati bila n > bf_max_n. Backtracking / B&B dihentikan bila node > node_limit
    (status DNF = did not finish). Waktu DNF dicatat terpisah (waktu_dnf_rata2_s) = waktu sampai dihentikan (batas bawah).
  * Memori hanya diukur pada `mem_repeats` instance pertama dan hanya bila waktu solve <= mem_max_detik
    (tracemalloc memperlambat sekitar 10x); selain itu kolom memori dikosongkan.
  * Acuan kebenaran = DP. Kolom persen_optimal = nilai algoritma / nilai DP.
"""
import argparse
import csv
import math
import os
import statistics
import sys
import time
import tracemalloc

from algorithms import backtracking, branch_and_bound, brute_force, dp, greedy
from algorithms.limits import NodeLimitExceeded
from data.generator import generate_instance

DEFAULT_UKURAN = [10, 15, 20, 25, 30, 50, 100]
DEFAULT_RATIO = 0.5
DEFAULT_SEED = 2024
DEFAULT_REPEATS = 5
DEFAULT_NODE_LIMIT = 5_000_000
DEFAULT_BF_MAX_N = 25
DEFAULT_OUT = os.path.join(os.path.dirname(__file__), "hasil")
UKURAN_PEMANGKASAN = [8, 10, 12, 14, 16, 18, 20, 22, 24]

# (nama, modul, kunci tipe batas). "node" = menerima max_nodes.
ALGORITMA = [
    ("Brute Force", brute_force, None),
    ("Greedy", greedy, None),
    ("DP 0/1 Knapsack", dp, None),
    ("Backtracking", backtracking, "node"),
    ("Branch and Bound", branch_and_bound, "node"),
]
NAMA_ALGORITMA = [a[0] for a in ALGORITMA]
OPTIMAL = {"Brute Force", "DP 0/1 Knapsack", "Backtracking", "Branch and Bound"}


# ---------------------------------------------------------------- pengukuran satu proses
def _panggil(modul, items, budget, node_limit):
    kw = {"max_nodes": node_limit} if modul in (backtracking, branch_and_bound) else {}
    return modul.solve(items, budget, **kw)


def ukur_waktu(modul, items, budget, node_limit=DEFAULT_NODE_LIMIT, min_total=0.02, max_loops=2000):
    """Mengembalikan (detik_per_panggilan, hasil_solve). Melempar NodeLimitExceeded bila DNF."""
    mulai = time.perf_counter()
    hasil = _panggil(modul, items, budget, node_limit)
    t0 = time.perf_counter() - mulai
    if t0 >= min_total / 4:
        return t0, hasil
    loops = min(max_loops, max(2, math.ceil(min_total / max(t0, 1e-7))))
    mulai = time.perf_counter()
    for _ in range(loops):
        _panggil(modul, items, budget, node_limit)
    return (time.perf_counter() - mulai) / loops, hasil


def ukur_memori_kib(modul, items, budget, node_limit=DEFAULT_NODE_LIMIT):
    """Puncak memori tambahan (KiB) selama solve(), diukur dengan tracemalloc."""
    tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        _panggil(modul, items, budget, node_limit)
        _, puncak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return puncak / 1024


# ---------------------------------------------------------------- eksperimen utama
def jalankan_eksperimen(ukuran=None, repeats=DEFAULT_REPEATS, ratio=DEFAULT_RATIO, seed=DEFAULT_SEED,
                        node_limit=DEFAULT_NODE_LIMIT, bf_max_n=DEFAULT_BF_MAX_N, mem_repeats=2,
                        mem_max_detik=2.0, algoritma=None, log=None):
    """Mengembalikan list dict: satu baris per (n, repetisi, algoritma)."""
    ukuran = list(ukuran or DEFAULT_UKURAN)
    algoritma = algoritma or ALGORITMA
    baris = []
    for n in ukuran:
        for r in range(repeats):
            items, budget = generate_instance(n, seed=seed + r, ratio=ratio)
            nilai_dp = dp.solve(items, budget)[1]
            for nama, modul, _ in algoritma:
                row = {"n": n, "ulangan": r + 1, "seed": seed + r, "anggaran": budget, "algoritma": nama,
                       "status": "OK", "waktu_s": None, "memori_kib": None, "nodes": None,
                       "nilai": None, "biaya": None, "nilai_dp": nilai_dp}
                if modul is brute_force and n > bf_max_n:
                    row["status"] = "SKIP"
                    baris.append(row)
                    continue
                mulai = time.perf_counter()
                try:
                    detik, (sel, nilai, biaya, nodes) = ukur_waktu(modul, items, budget, node_limit)
                except NodeLimitExceeded:
                    row["status"] = "DNF"
                    row["waktu_s"] = time.perf_counter() - mulai   # waktu sampai dihentikan (batas bawah)
                    baris.append(row)
                    continue
                row.update(waktu_s=detik, nodes=nodes, nilai=nilai, biaya=biaya)
                if r < mem_repeats and detik <= mem_max_detik:   # tracemalloc ~10x lebih lambat
                    row["memori_kib"] = ukur_memori_kib(modul, items, budget, node_limit)
                baris.append(row)
            if log:
                log(f"n={n} ulangan {r + 1}/{repeats} selesai")
    return baris


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def _std(xs):
    xs = [x for x in xs if x is not None]
    return statistics.pstdev(xs) if len(xs) > 1 else 0.0 if xs else None


def ringkas(baris):
    """Rata-rata per (n, algoritma). Waktu/memori/node hanya dari run berstatus OK."""
    kunci = []
    for b in baris:
        k = (b["n"], b["algoritma"])
        if k not in kunci:
            kunci.append(k)
    out = []
    for n, nama in kunci:
        sub = [b for b in baris if b["n"] == n and b["algoritma"] == nama]
        ok = [b for b in sub if b["status"] == "OK"]
        dnf = [b for b in sub if b["status"] == "DNF"]
        skip = [b for b in sub if b["status"] == "SKIP"]
        persen = [100.0 * b["nilai"] / b["nilai_dp"] if b["nilai_dp"] else 100.0 for b in ok]
        if skip:
            status = "SKIP"
        elif dnf:
            status = f"DNF ({len(dnf)}/{len(sub)})"
        else:
            status = "OK"
        out.append({
            "n": n, "algoritma": nama, "status": status, "ulangan": len(sub), "ok": len(ok),
            "waktu_rata2_s": _mean([b["waktu_s"] for b in ok]),
            "waktu_std_s": _std([b["waktu_s"] for b in ok]),
            "waktu_dnf_rata2_s": _mean([b["waktu_s"] for b in dnf]),
            "memori_rata2_kib": _mean([b["memori_kib"] for b in ok]),
            "nodes_rata2": _mean([b["nodes"] for b in ok]),
            "nilai_rata2": _mean([b["nilai"] for b in ok]),
            "biaya_rata2": _mean([b["biaya"] for b in ok]),
            "persen_optimal_rata2": _mean(persen),
            "jumlah_optimal": sum(1 for b in ok if b["nilai"] == b["nilai_dp"]),
        })
    return out


def periksa_kebenaran(baris):
    """Algoritma yang menjamin optimal harus sama dengan DP. Mengembalikan daftar pelanggaran."""
    return [b for b in baris if b["status"] == "OK" and b["algoritma"] in OPTIMAL and b["nilai"] != b["nilai_dp"]]


# ---------------------------------------------------------------- batas praktis Brute Force
def cari_batas_brute_force(batas_detik=1.0, n_awal=10, n_maks=DEFAULT_BF_MAX_N, ratio=DEFAULT_RATIO,
                           seed=DEFAULT_SEED, repeats=2, ekstrapolasi=(30, 40, 50, 100)):
    """Naikkan n sampai rata-rata waktu Brute Force > batas_detik.

    Mengembalikan (baris, batas_n). batas_n = n pertama yang tidak praktis (None bila belum
    tercapai sampai n_maks). Baris juga memuat PERKIRAAN untuk n besar: waktu(n) = waktu(n0) x 2^(n-n0).
    """
    baris, batas_n, terakhir = [], None, None
    for n in range(n_awal, n_maks + 1):
        waktu = []
        for r in range(repeats):
            items, budget = generate_instance(n, seed=seed + r, ratio=ratio)
            waktu.append(ukur_waktu(brute_force, items, budget, min_total=0.02)[0])
        rata = statistics.fmean(waktu)
        praktis = rata <= batas_detik
        baris.append({"n": n, "subset": 2 ** n, "waktu_s": rata, "jenis": "terukur",
                      "praktis": "ya" if praktis else "tidak"})
        terakhir = (n, rata)
        if not praktis:
            batas_n = n
            break
    if terakhir:
        n0, t0 = terakhir
        for n in ekstrapolasi:
            if n > n0:
                t = t0 * 2.0 ** (n - n0)
                baris.append({"n": n, "subset": 2 ** n, "waktu_s": t, "jenis": "perkiraan",
                              "praktis": "ya" if t <= batas_detik else "tidak"})
    return baris, batas_n


# ---------------------------------------------------------------- efektivitas pemangkasan
def eksperimen_pemangkasan(ukuran=None, repeats=DEFAULT_REPEATS, ratio=DEFAULT_RATIO, seed=DEFAULT_SEED,
                           node_limit=60_000_000):
    """Jumlah node Backtracking vs Branch and Bound dibanding pohon penuh 2^(n+1)-1."""
    out = []
    for n in (ukuran or UKURAN_PEMANGKASAN):
        bt, bb, tbt, tbb = [], [], [], []
        for r in range(repeats):
            items, budget = generate_instance(n, seed=seed + r, ratio=ratio)
            t, (_, v1, c1, n1) = ukur_waktu(backtracking, items, budget, node_limit)
            t2, (_, v2, c2, n2) = ukur_waktu(branch_and_bound, items, budget, node_limit)
            assert (v1, c1) == (v2, c2), "Backtracking dan B&B harus sama-sama optimal"
            bt.append(n1); bb.append(n2); tbt.append(t); tbb.append(t2)
        penuh = 2 ** (n + 1) - 1
        mbt, mbb = statistics.fmean(bt), statistics.fmean(bb)
        out.append({"n": n, "node_pohon_penuh": penuh, "node_backtracking": mbt, "node_bnb": mbb,
                    "pangkas_backtracking_persen": 100 * (1 - mbt / penuh),
                    "pangkas_bnb_persen": 100 * (1 - mbb / penuh),
                    "rasio_bt_per_bnb": mbt / mbb,
                    "waktu_backtracking_s": statistics.fmean(tbt), "waktu_bnb_s": statistics.fmean(tbb)})
    return out


# ---------------------------------------------------------------- tulis CSV
def tulis_csv(path, baris, kolom=None):
    if not baris:
        return
    kolom = kolom or list(baris[0].keys())
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=kolom)
        w.writeheader()
        for b in baris:
            w.writerow({k: ("" if b.get(k) is None else (f"{b[k]:.9g}" if isinstance(b[k], float) else b[k]))
                        for k in kolom})


def tabel_nilai(ringkasan):
    """Tabel perbandingan nilai hasil (n x algoritma) untuk laporan."""
    kolom = ["n", "algoritma", "status", "nilai_rata2", "biaya_rata2", "persen_optimal_rata2", "jumlah_optimal", "ok"]
    return [{k: r[k] for k in kolom} for r in ringkasan]


def jalankan_semua(out=DEFAULT_OUT, ukuran=None, repeats=DEFAULT_REPEATS, ratio=DEFAULT_RATIO, seed=DEFAULT_SEED,
                   node_limit=DEFAULT_NODE_LIMIT, bf_max_n=DEFAULT_BF_MAX_N, batas_detik=1.0,
                   ukuran_pemangkasan=None, plot=True, log=print):
    """Menjalankan semua eksperimen dan menyimpan CSV (+ PNG). Mengembalikan dict hasil."""
    os.makedirs(out, exist_ok=True)
    log("[1/3] Eksperimen utama (waktu, memori, nilai)...")
    mentah = jalankan_eksperimen(ukuran, repeats, ratio, seed, node_limit, bf_max_n, log=log)
    salah = periksa_kebenaran(mentah)
    if salah:
        raise AssertionError(f"{len(salah)} hasil algoritma optimal berbeda dari DP: {salah[0]}")
    ring = ringkas(mentah)
    tulis_csv(os.path.join(out, "hasil_mentah.csv"), mentah)
    tulis_csv(os.path.join(out, "ringkasan.csv"), ring)
    tulis_csv(os.path.join(out, "perbandingan_nilai.csv"), tabel_nilai(ring))

    log("[2/3] Mencari batas praktis Brute Force...")
    batas_rows, batas_n = cari_batas_brute_force(batas_detik, ratio=ratio, seed=seed, n_maks=bf_max_n)
    tulis_csv(os.path.join(out, "batas_brute_force.csv"), batas_rows)

    log("[3/3] Efektivitas pemangkasan Backtracking vs Branch and Bound...")
    pangkas = eksperimen_pemangkasan(ukuran_pemangkasan, repeats, ratio, seed)
    tulis_csv(os.path.join(out, "pemangkasan_bt_vs_bnb.csv"), pangkas)

    if plot:
        from benchmark import grafik
        for p in grafik.buat_semua(ring, batas_rows, pangkas, out, batas_detik):
            log(f"grafik: {p}")
    log(f"Batas praktis Brute Force (> {batas_detik} detik): n = {batas_n}")
    log(f"Hasil disimpan di {out}")
    return {"mentah": mentah, "ringkasan": ring, "batas": batas_rows, "batas_n": batas_n, "pemangkasan": pangkas}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Benchmark lima algoritma knapsack")
    ap.add_argument("--n", type=int, nargs="+", help=f"ukuran n (default {DEFAULT_UKURAN})")
    ap.add_argument("--repeats", type=int, default=DEFAULT_REPEATS, help="jumlah instance acak per n")
    ap.add_argument("--ratio", type=float, default=DEFAULT_RATIO, help="anggaran = ratio x total biaya")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--node-limit", type=int, default=DEFAULT_NODE_LIMIT, help="batas node Backtracking/B&B (DNF)")
    ap.add_argument("--bf-max-n", type=int, default=DEFAULT_BF_MAX_N, help="Brute Force dilewati bila n lebih besar")
    ap.add_argument("--batas-detik", type=float, default=1.0, help="ambang 'praktis' Brute Force (detik)")
    ap.add_argument("--out", default=DEFAULT_OUT, help="folder keluaran CSV/PNG")
    ap.add_argument("--no-plot", action="store_true", help="tidak membuat grafik PNG")
    ap.add_argument("--cepat", action="store_true", help="versi singkat untuk uji coba")
    a = ap.parse_args(argv)
    if a.cepat:
        a.n = a.n or [8, 10, 12, 20]
        a.repeats = min(a.repeats, 2)
        a.bf_max_n = min(a.bf_max_n, 16)
        ukuran_pangkas = [8, 10, 12]
    else:
        ukuran_pangkas = None
    jalankan_semua(a.out, a.n, a.repeats, a.ratio, a.seed, a.node_limit, a.bf_max_n, a.batas_detik,
                   ukuran_pangkas, plot=not a.no_plot)
    return 0


if __name__ == "__main__":
    sys.exit(main())

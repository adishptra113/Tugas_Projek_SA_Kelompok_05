"""Menjalankan semua algoritma yang tersedia pada data yang SAMA, lalu membandingkannya.

Contoh:
    python main.py                                   # data acak n=15, seed=42
    python main.py --n 20 --seed 7 --ratio 0.4       # data acak lain
    python main.py --csv data/studi_kasus_kegiatan_kampus.csv --budget 15000
    python main.py --csv data/sample_items.csv --budget 5 --detail
"""
import argparse
import importlib
import sys
import time

from algorithms.limits import NodeLimitExceeded
from data.csv_io import read_items
from data.generator import generate_instance

# (nama tampilan, nama modul). Modul yang belum ada (milik anggota lain) otomatis dilewati.
ALGORITMA = [
    ("Brute Force", "algorithms.brute_force"),
    ("Greedy", "algorithms.greedy"),
    ("DP 0/1 Knapsack", "algorithms.dp"),
    ("Backtracking", "algorithms.backtracking"),
    ("Branch and Bound", "algorithms.branch_and_bound"),
]
BATAS_BRUTE_FORCE = 25
BATAS_NODE = 5_000_000     # Backtracking / B&B dihentikan bila node melewati batas ini


def muat_algoritma():
    tersedia = []
    for nama, modul in ALGORITMA:
        try:
            tersedia.append((nama, importlib.import_module(modul)))
        except ModuleNotFoundError as e:
            if e.name != modul:      # error lain di dalam modul harus tetap terlihat
                raise
    return tersedia


def bandingkan(items, budget, algoritma=None):
    """Mengembalikan list dict hasil tiap algoritma (nama, value, cost, nodes, detik, selected)."""
    hasil = []
    for nama, modul in (algoritma if algoritma is not None else muat_algoritma()):
        if modul.__name__.endswith("brute_force") and len(items) > BATAS_BRUTE_FORCE:
            hasil.append({"nama": nama, "dilewati": f"n > {BATAS_BRUTE_FORCE}"})
            continue
        kw = {"max_nodes": BATAS_NODE} if modul.__name__.endswith(("backtracking", "branch_and_bound")) else {}
        mulai = time.perf_counter()
        try:
            selected, value, cost, nodes = modul.solve(items, budget, **kw)
        except NodeLimitExceeded:
            hasil.append({"nama": nama, "dilewati": f"> {BATAS_NODE} node"})
            continue
        hasil.append({"nama": nama, "value": value, "cost": cost, "nodes": nodes,
                      "detik": time.perf_counter() - mulai, "selected": selected})
    return hasil


def cetak_tabel(hasil, optimal):
    print(f"{'Algoritma':<18}{'Nilai':>10}{'Biaya':>10}{'Node/Sel':>14}{'Waktu (s)':>12}  Status")
    print("-" * 74)
    for h in hasil:
        if "dilewati" in h:
            print(f"{h['nama']:<18}{'-':>10}{'-':>10}{'-':>14}{'-':>12}  dilewati ({h['dilewati']})")
            continue
        status = "optimal" if h["value"] == optimal else f"SUBOPTIMAL (-{optimal - h['value']})"
        print(f"{h['nama']:<18}{h['value']:>10}{h['cost']:>10}{h['nodes']:>14}{h['detik']:>12.6f}  {status}")


def nilai_optimal(hasil):
    """Nilai terbaik di antara algoritma yang menjamin optimal (selain Greedy)."""
    kandidat = [h["value"] for h in hasil if "value" in h and h["nama"] != "Greedy"]
    return max(kandidat) if kandidat else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Perencana Anggaran Knapsack - perbandingan algoritma")
    ap.add_argument("--csv", help="file CSV (name,cost,value); bila kosong dipakai data acak")
    ap.add_argument("--budget", type=int, help="anggaran (wajib bila memakai --csv)")
    ap.add_argument("--n", type=int, default=15, help="jumlah item acak (default 15)")
    ap.add_argument("--seed", type=int, default=42, help="seed data acak (default 42)")
    ap.add_argument("--ratio", type=float, default=0.5, help="anggaran = ratio x total biaya (default 0.5)")
    ap.add_argument("--detail", action="store_true", help="tampilkan item terpilih tiap algoritma")
    a = ap.parse_args(argv)

    if a.csv:
        if a.budget is None:
            ap.error("--budget wajib diisi bila memakai --csv")
        items, budget = read_items(a.csv), a.budget
        sumber = f"CSV {a.csv}"
    else:
        items, budget = generate_instance(a.n, seed=a.seed, ratio=a.ratio)
        sumber = f"acak n={a.n}, seed={a.seed}, ratio={a.ratio}"

    print(f"Data     : {sumber}")
    print(f"Item     : {len(items)}   Anggaran: {budget}\n")
    hasil = bandingkan(items, budget)
    optimal = nilai_optimal(hasil)
    cetak_tabel(hasil, optimal)

    if a.detail:
        for h in hasil:
            if "selected" in h:
                print(f"\n{h['nama']}: " + (", ".join(i["name"] for i in h["selected"]) or "(tidak ada)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

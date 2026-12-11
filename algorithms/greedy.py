"""Greedy untuk 0/1 Knapsack (Perencana Anggaran).

Strategi: urutkan item dari rasio nilai/biaya TERBESAR, lalu ambil setiap item
yang masih muat dalam sisa anggaran. Cepat (O(n log n)) tetapi TIDAK selalu
optimal untuk 0/1 knapsack (lihat algorithms/greedy_failure.py).

Antarmuka (sama dengan seluruh kelompok):
    solve(items, budget) -> (selected_items, total_value, total_cost, nodes_visited)

Aturan yang dipakai (agar hasil deterministik dan dapat dijelaskan di laporan):
  * Item bernilai 0 tidak pernah dipilih (tidak menambah manfaat, hanya memakan dana).
  * Item berbiaya 0 (dan bernilai > 0) dianggap rasio tak hingga -> diambil lebih dulu.
  * Rasio dibandingkan sebagai pecahan eksak (tanpa floating point).
  * Rasio sama -> nilai lebih besar dulu; masih sama -> urutan input.
  * Item yang tidak muat DILEWATI, pemindaian lanjut ke item berikutnya.
  * nodes_visited = jumlah item yang diperiksa pada pemindaian = n.
  * selected_items dikembalikan dalam urutan input.
"""
from fractions import Fraction

from .common import validate_budget, validate_items


def _sort_key(index, item):
    cost, value = item["cost"], item["value"]
    if cost == 0:
        return (0, Fraction(0), -value, index)          # rasio tak hingga
    return (1, -Fraction(value, cost), -value, index)    # rasio menurun


def solve(items, budget):
    validate_items(items)
    validate_budget(budget)

    candidates = [(i, it) for i, it in enumerate(items) if it["value"] > 0]
    candidates.sort(key=lambda p: _sort_key(p[0], p[1]))

    remaining = budget
    chosen = []          # indeks asli
    nodes = 0
    for idx, it in candidates:
        nodes += 1
        if it["cost"] <= remaining:
            chosen.append(idx)
            remaining -= it["cost"]
    nodes += len(items) - len(candidates)   # item bernilai 0 juga "diperiksa" lalu dibuang

    chosen.sort()
    selected = [items[i] for i in chosen]
    total_value = sum(it["value"] for it in selected)
    total_cost = sum(it["cost"] for it in selected)
    return selected, total_value, total_cost, nodes

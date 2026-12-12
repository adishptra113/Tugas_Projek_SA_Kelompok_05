"""Branch and Bound untuk 0/1 Knapsack (Perencana Anggaran).

Pohon keputusan sama seperti Backtracking (ambil / tidak ambil), tetapi memakai dua pemangkasan:
  1. kelayakan : cabang AMBIL yang melebihi anggaran tidak diteruskan,
  2. BATAS ATAS: tiap node dihitung batas atas nilai yang masih mungkin dicapai dengan
     knapsack PECAHAN (fractional) pada item tersisa yang sudah diurutkan menurut rasio
     nilai/biaya terbesar. Node dipangkas bila batas atas tidak mungkin mengalahkan solusi terbaik.

Rincian:
  * Item bernilai 0 dibuang (tidak pernah menguntungkan, hanya menambah biaya).
  * Urutan rasio nilai/biaya menurun memakai Fraction (eksak); biaya 0 = rasio tak hingga.
  * Batas atas = nilai saat ini + item utuh yang muat + bagian pecahan item pertama yang
    tidak muat. Karena nilai bilangan bulat, bagian pecahan dibulatkan ke bawah (floor) -
    batas tetap valid dan perhitungannya memakai bilangan bulat saja.
  * Node dipangkas bila  batas < nilai_terbaik,
    atau  batas == nilai_terbaik DAN biaya_sekarang >= biaya_terbaik
    (hanya bisa seri nilai dengan biaya tidak lebih kecil -> tidak memperbaiki aturan tie-break).
  * Cabang AMBIL dijelajahi lebih dulu agar solusi bagus cepat ditemukan (batas makin tajam).

Antarmuka: solve(items, budget) -> (selected_items, total_value, total_cost, nodes_visited)
Parameter opsional: max_nodes (lihat algorithms/limits.py).

nodes_visited: jumlah node yang dikunjungi (dipanggil), termasuk akar dan node yang langsung
dipangkas oleh batas atas. Definisi sama dengan Backtracking sehingga keduanya sebanding.

Kompleksitas: kasus terburuk O(n * 2^n) (batas dihitung O(n) per node); pada praktiknya jauh
lebih sedikit node dibanding Backtracking. Ruang O(n).
"""
from fractions import Fraction

from .common import validate_budget, validate_items
from .limits import NodeLimitExceeded, ensure_recursion_limit


def _ratio_key(pair):
    _, it = pair
    c, v = it["cost"], it["value"]
    if c == 0:
        return (0, Fraction(0), -v)
    return (1, -Fraction(v, c), -v)


def solve(items, budget, max_nodes=None):
    validate_items(items)
    validate_budget(budget)

    cand = [(i, it) for i, it in enumerate(items) if it["value"] > 0]
    cand.sort(key=_ratio_key)          # sort stabil: seri -> urutan input
    m = len(cand)
    idx = [p[0] for p in cand]
    costs = [p[1]["cost"] for p in cand]
    values = [p[1]["value"] for p in cand]
    ensure_recursion_limit(m)

    def upper_bound(i, remaining, value):
        ub = value
        for k in range(i, m):
            if costs[k] <= remaining:
                remaining -= costs[k]
                ub += values[k]
            else:
                ub += remaining * values[k] // costs[k]   # pecahan, dibulatkan ke bawah
                break
        return ub

    best = {"value": 0, "cost": 0, "path": []}
    path = []
    nodes = 0

    def dfs(i, cost, value):
        nonlocal nodes
        nodes += 1
        if max_nodes is not None and nodes > max_nodes:
            raise NodeLimitExceeded(max_nodes)

        # subset parsial saat ini sudah layak -> kandidat solusi
        if value > best["value"] or (value == best["value"] and cost < best["cost"]):
            best["value"], best["cost"], best["path"] = value, cost, path[:]
        if i == m:
            return

        ub = upper_bound(i, budget - cost, value)
        if ub < best["value"] or (ub == best["value"] and cost >= best["cost"]):
            return   # PANGKAS: tidak mungkin memperbaiki solusi terbaik

        if cost + costs[i] <= budget:                       # AMBIL
            path.append(idx[i])
            dfs(i + 1, cost + costs[i], value + values[i])
            path.pop()
        dfs(i + 1, cost, value)                             # TIDAK AMBIL

    dfs(0, 0, 0)
    chosen = sorted(best["path"])
    selected = [items[k] for k in chosen]
    return selected, best["value"], best["cost"], nodes

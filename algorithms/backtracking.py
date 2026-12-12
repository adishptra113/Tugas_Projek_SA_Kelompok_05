"""Backtracking untuk 0/1 Knapsack (Perencana Anggaran).

Pohon keputusan biner: pada tiap level i kita memutuskan item ke-i
    * AMBIL       (hanya bila biaya total masih <= anggaran  -> PEMANGKASAN),
    * TIDAK AMBIL.
Item diproses sesuai urutan input (tanpa pengurutan). Satu-satunya pemangkasan adalah
"cabang AMBIL yang membuat biaya melebihi anggaran tidak diteruskan". Tidak ada batas atas,
sehingga ruang pencarian masih bisa mendekati 2^n bila anggaran longgar.

Antarmuka (disepakati kelompok):
    solve(items, budget) -> (selected_items, total_value, total_cost, nodes_visited)
Parameter opsional: max_nodes (lihat algorithms/limits.py).

Definisi nodes_visited (sama dengan Branch and Bound):
    jumlah node pohon keputusan yang DIKUNJUNGI (dipanggil), termasuk akar.
    Cabang AMBIL yang melebihi anggaran dipangkas SEBELUM dikunjungi, jadi tidak dihitung.
    Pohon penuh tanpa pemangkasan berisi 2^(n+1) - 1 node.

Aturan tie-break kelompok: nilai terbesar, lalu biaya terkecil.
Kompleksitas: waktu O(2^n) kasus terburuk, ruang O(n) (kedalaman rekursi).
"""
from .common import validate_budget, validate_items
from .limits import NodeLimitExceeded, ensure_recursion_limit


def solve(items, budget, max_nodes=None):
    validate_items(items)
    validate_budget(budget)
    n = len(items)
    costs = [it["cost"] for it in items]
    values = [it["value"] for it in items]
    ensure_recursion_limit(n)

    best = {"value": 0, "cost": 0, "path": []}   # subset kosong selalu layak
    path = []
    nodes = 0

    def dfs(i, cost, value):
        nonlocal nodes
        nodes += 1
        if max_nodes is not None and nodes > max_nodes:
            raise NodeLimitExceeded(max_nodes)

        if i == n:   # daun = satu subset lengkap yang layak
            if value > best["value"] or (value == best["value"] and cost < best["cost"]):
                best["value"], best["cost"], best["path"] = value, cost, path[:]
            return

        # cabang TIDAK AMBIL dulu: bila seri (nilai & biaya sama), subset dengan item lebih sedikit menang
        dfs(i + 1, cost, value)
        # cabang AMBIL (dipangkas bila melebihi anggaran)
        if cost + costs[i] <= budget:
            path.append(i)
            dfs(i + 1, cost + costs[i], value + values[i])
            path.pop()

    dfs(0, 0, 0)
    selected = [items[k] for k in best["path"]]
    return selected, best["value"], best["cost"], nodes

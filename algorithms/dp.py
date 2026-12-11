"""DP 0/1 Knapsack (Perencana Anggaran) - solusi OPTIMAL, pseudo-polinomial O(n * W).

Tabel yang dipakai (biaya TEPAT):
    dp[i][c] = nilai terbesar yang bisa diperoleh dari i item pertama dengan
               total biaya tepat c;  -1 bila biaya c tidak mungkin dicapai.
    dp[0][0] = 0, dp[0][c>0] = -1
    dp[i][c] = max( dp[i-1][c],  dp[i-1][c - cost_i] + value_i )   (jika c >= cost_i dan dapat dicapai)

Jawaban = nilai maksimum pada baris terakhir untuk c <= anggaran; bila ada beberapa
c dengan nilai sama, dipilih c TERKECIL (aturan tie-break kelompok: nilai terbesar,
lalu biaya terkecil). Item terpilih diperoleh dengan penelusuran balik (traceback).

Antarmuka:
    solve(items, budget) -> (selected_items, total_value, total_cost, nodes_visited)
    build_table(items, budget) -> dp (list of list), untuk visualisasi tabel DP

Catatan:
  * nodes_visited = jumlah sel tabel yang dihitung = n * (budget + 1).
  * Bila beberapa subset berbeda sama-sama punya nilai DAN biaya optimal, DP memilih
    salah satunya (mengutamakan tidak mengambil item ke-i bila hasilnya sama).
    Nilai dan biaya totalnya selalu sama dengan brute force; himpunan itemnya bisa berbeda.
  * Memori O(n * budget). Dibatasi max_cells agar tidak menghabiskan RAM.
"""
from .common import validate_budget, validate_items

MAX_CELLS_DEFAULT = 20_000_000
UNREACHABLE = -1


def build_table(items, budget, max_cells=MAX_CELLS_DEFAULT):
    validate_items(items)
    validate_budget(budget)
    n = len(items)
    if (n + 1) * (budget + 1) > max_cells:
        raise ValueError(
            f"Tabel DP {(n + 1)}x{budget + 1} melebihi batas {max_cells} sel. "
            "Kecilkan anggaran (ubah satuan, mis. ribuan) atau naikkan max_cells."
        )
    table = [[UNREACHABLE] * (budget + 1)]
    table[0][0] = 0
    for it in items:
        c, v = it["cost"], it["value"]
        prev = table[-1]
        row = prev[:]                      # opsi: tidak mengambil item ini
        for w in range(c, budget + 1):     # opsi: mengambil item ini (kosong bila c > budget)
            base = prev[w - c]
            if base != UNREACHABLE:
                cand = base + v
                if cand > row[w]:
                    row[w] = cand
        table.append(row)
    return table


def solve(items, budget, max_cells=MAX_CELLS_DEFAULT):
    table = build_table(items, budget, max_cells)
    n = len(items)
    last = table[n]

    best_value = max(last)                 # >= 0 karena dp[n][0] >= 0
    best_cost = last.index(best_value)     # indeks pertama = biaya terkecil

    chosen = []
    c = best_cost
    for i in range(n, 0, -1):
        if table[i][c] != table[i - 1][c]:  # nilai berubah -> item ke-i diambil
            chosen.append(i - 1)
            c -= items[i - 1]["cost"]
    chosen.reverse()

    selected = [items[k] for k in chosen]
    return selected, best_value, best_cost, n * (budget + 1)

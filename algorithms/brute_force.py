"""Brute Force untuk 0/1 Knapsack (Perencana Anggaran).

Mencoba SEMUA 2^n subset item, lalu memilih subset dengan nilai total terbesar
yang biayanya tidak melebihi anggaran.

Antarmuka (disepakati seluruh kelompok):
    solve(items, budget) -> (selected_items, total_value, total_cost, nodes_visited)

    items  : list of dict {"name": str, "cost": int, "value": int}
    budget : int (>= 0)

Aturan tie-break (agar hasil selalu deterministik):
    1. nilai total lebih besar menang,
    2. jika nilai sama, biaya total lebih kecil menang,
    3. jika masih sama, subset yang pertama ditemukan menang.

Kompleksitas waktu O(2^n), ruang O(n).
Enumerasi memakai Gray code: setiap langkah hanya membalik satu item,
sehingga biaya dan nilai diperbarui dalam O(1).
"""

MAX_N_DEFAULT = 25  # 2^25 ~ 33 juta subset; lebih dari ini terlalu lama untuk Python


def validate_items(items):
    """Memastikan format items benar. Melempar ValueError/TypeError bila salah."""
    if not isinstance(items, (list, tuple)):
        raise TypeError("items harus berupa list of dict")
    for idx, it in enumerate(items):
        if not isinstance(it, dict):
            raise TypeError(f"item ke-{idx} bukan dict")
        for key in ("name", "cost", "value"):
            if key not in it:
                raise ValueError(f"item ke-{idx} tidak punya field '{key}'")
        for key in ("cost", "value"):
            v = it[key]
            if isinstance(v, bool) or not isinstance(v, int):
                raise TypeError(f"item ke-{idx}: '{key}' harus bilangan bulat (int)")
            if v < 0:
                raise ValueError(f"item ke-{idx}: '{key}' tidak boleh negatif")


def solve(items, budget, max_n=MAX_N_DEFAULT):
    validate_items(items)
    if isinstance(budget, bool) or not isinstance(budget, int):
        raise TypeError("budget harus bilangan bulat (int)")
    if budget < 0:
        raise ValueError("budget tidak boleh negatif")
    n = len(items)
    if n > max_n:
        raise ValueError(
            f"Brute force dibatasi n <= {max_n} (2^{n} subset terlalu besar). "
            "Naikkan max_n jika memang disengaja."
        )

    costs = [it["cost"] for it in items]
    values = [it["value"] for it in items]

    # Subset kosong = subset ke-0 (selalu layak karena budget >= 0).
    cur_mask = 0
    cur_cost = 0
    cur_value = 0
    best_mask, best_cost, best_value = 0, 0, 0
    nodes = 1  # subset kosong sudah diperiksa

    total_subsets = 1 << n
    for i in range(1, total_subsets):
        bit = (i & -i).bit_length() - 1      # indeks item yang dibalik (Gray code)
        flag = 1 << bit
        if cur_mask & flag:                   # item keluar dari subset
            cur_mask ^= flag
            cur_cost -= costs[bit]
            cur_value -= values[bit]
        else:                                 # item masuk ke subset
            cur_mask |= flag
            cur_cost += costs[bit]
            cur_value += values[bit]
        nodes += 1

        if cur_cost <= budget:
            if (cur_value > best_value) or (cur_value == best_value and cur_cost < best_cost):
                best_mask, best_cost, best_value = cur_mask, cur_cost, cur_value

    selected = [items[k] for k in range(n) if best_mask >> k & 1]
    return selected, best_value, best_cost, nodes

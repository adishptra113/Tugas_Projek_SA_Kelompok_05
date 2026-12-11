"""Pengujian Anggota 2: Greedy dan DP 0/1 Knapsack.

Pembanding independen:
  * brute force milik Anggota 1,
  * enumerasi itertools.combinations,
  * DP 1 dimensi klasik (ditulis ulang di file ini),
  * implementasi ulang aturan Greedy dengan cmp_to_key + perkalian silang.
Ditambah pengujian EKSHAUSTIF: semua instance kecil dicoba satu per satu.
"""
import copy
import functools
import itertools
import os
import random

import pytest

from algorithms import brute_force, dp, greedy
from algorithms.greedy_failure import CONTOH_KASUS, jalankan_contoh, statistik_greedy
from data.csv_io import read_items
from data.generator import generate_budget, generate_instance, generate_items

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


# ---------- pembanding independen ----------
def dp1d_value(items, budget):
    best = [0] * (budget + 1)
    for it in items:
        c, v = it["cost"], it["value"]
        for w in range(budget, c - 1, -1):
            best[w] = max(best[w], best[w - c] + v)
    return best[budget]


def combos_value(items, budget):
    best = 0
    for r in range(len(items) + 1):
        for combo in itertools.combinations(items, r):
            if sum(i["cost"] for i in combo) <= budget:
                best = max(best, sum(i["value"] for i in combo))
    return best


def greedy_oracle(items, budget):
    """Implementasi ulang spesifikasi Greedy memakai perkalian silang (tanpa Fraction)."""
    cand = [(i, it) for i, it in enumerate(items) if it["value"] > 0]

    def cmp(a, b):
        (ia, x), (ib, y) = a, b
        # urutkan rasio value/cost menurun; cost 0 = tak hingga
        if x["cost"] == 0 and y["cost"] != 0:
            return -1
        if y["cost"] == 0 and x["cost"] != 0:
            return 1
        if x["cost"] != 0:
            lhs, rhs = x["value"] * y["cost"], y["value"] * x["cost"]
            if lhs != rhs:
                return -1 if lhs > rhs else 1
        if x["value"] != y["value"]:
            return -1 if x["value"] > y["value"] else 1
        return -1 if ia < ib else (1 if ia > ib else 0)

    cand.sort(key=functools.cmp_to_key(cmp))
    left, taken = budget, []
    for i, it in cand:
        if it["cost"] <= left:
            taken.append(i)
            left -= it["cost"]
    return sorted(taken)


def idx_of(items, selected):
    return sorted(next(k for k, it in enumerate(items) if it is s) for s in selected)


def check_consistent(items, budget, res):
    sel, value, cost, _ = res
    assert cost <= budget
    assert cost == sum(i["cost"] for i in sel)
    assert value == sum(i["value"] for i in sel)
    ids = [id(i) for i in sel]
    assert len(ids) == len(set(ids))
    assert all(any(s is i for i in items) for s in sel)


# =====================================================================
#                              GREEDY
# =====================================================================
def test_greedy_kasus_klasik_gagal():
    name, items, budget, _ = CONTOH_KASUS[0]
    sel, val, cost, _ = greedy.solve(items, budget)
    assert [i["name"] for i in sel] == ["A", "B"] and (val, cost) == (160, 30)


def test_greedy_semua_contoh_gagal_benar_benar_suboptimal():
    hasil = jalankan_contoh()
    assert len(hasil) == 3
    for h in hasil:
        assert h["greedy_value"] < h["optimal_value"], h["judul"]
    assert [(h["greedy_value"], h["optimal_value"]) for h in hasil] == [(160, 220), (2, 199), (7, 10)]


def test_greedy_contoh_gagal_optimal_diverifikasi_brute_force():
    for _, items, budget, _ in CONTOH_KASUS:
        assert dp.solve(items, budget)[1] == brute_force.solve(items, budget)[1]


def test_greedy_kasus_tepi():
    assert greedy.solve([], 10) == ([], 0, 0, 0)
    it = [{"name": "A", "cost": 1, "value": 5}]
    assert greedy.solve(it, 0)[:3] == ([], 0, 0)
    assert greedy.solve(it, 1)[:3] == (it, 5, 1)
    big = [{"name": str(i), "cost": 50, "value": 9} for i in range(4)]
    assert greedy.solve(big, 10)[:3] == ([], 0, 0)


def test_greedy_semua_muat_maka_optimal():
    items = generate_items(12, seed=5)
    total = sum(i["cost"] for i in items)
    sel, val, cost, _ = greedy.solve(items, total)
    assert len(sel) == 12 and val == sum(i["value"] for i in items)


def test_greedy_item_gratis_selalu_diambil_bahkan_budget_nol():
    items = [{"name": "Gratis", "cost": 0, "value": 3}, {"name": "X", "cost": 1, "value": 99}]
    sel, val, cost, _ = greedy.solve(items, 0)
    assert [i["name"] for i in sel] == ["Gratis"] and (val, cost) == (3, 0)


def test_greedy_item_nilai_nol_tidak_dipilih():
    items = [{"name": "Nol", "cost": 1, "value": 0}, {"name": "Ok", "cost": 1, "value": 1}]
    sel, val, cost, _ = greedy.solve(items, 10)
    assert [i["name"] for i in sel] == ["Ok"] and cost == 1


def test_greedy_rasio_sama_nilai_lebih_besar_dulu():
    # rasio sama (2); item bernilai 8 harus lebih dulu daripada 4, sehingga yang 4 tidak muat
    items = [{"name": "kecil", "cost": 2, "value": 4}, {"name": "besar", "cost": 4, "value": 8}]
    sel, val, _, _ = greedy.solve(items, 4)
    assert [i["name"] for i in sel] == ["besar"] and val == 8


def test_greedy_rasio_sama_nilai_sama_urutan_input():
    items = [{"name": "p", "cost": 3, "value": 6}, {"name": "q", "cost": 3, "value": 6}]
    sel, _, _, _ = greedy.solve(items, 3)
    assert [i["name"] for i in sel] == ["p"]


def test_greedy_pembanding_rasio_eksak_tanpa_floating_error():
    # 1/3 vs 333333333333333/999999999999999 persis sama; float bisa salah urut.
    items = [{"name": "a", "cost": 3, "value": 1},
             {"name": "b", "cost": 999999999999999, "value": 333333333333333}]
    assert idx_of(items, greedy.solve(items, 3)[0]) == greedy_oracle(items, 3)


def test_greedy_melewati_item_tak_muat_lalu_lanjut():
    items = [{"name": "A", "cost": 6, "value": 12},      # rasio 2, muat
             {"name": "B", "cost": 8, "value": 15},      # rasio 1.875, tidak muat (sisa 4)
             {"name": "C", "cost": 4, "value": 5}]       # rasio 1.25, muat
    sel, val, cost, _ = greedy.solve(items, 10)
    assert [i["name"] for i in sel] == ["A", "C"] and (val, cost) == (17, 10)


def test_greedy_input_tidak_diubah_dan_urutan_output_sesuai_input():
    items = generate_items(15, seed=2)
    snap = copy.deepcopy(items)
    sel = greedy.solve(items, generate_budget(items, 0.5))[0]
    assert items == snap
    idx = idx_of(items, sel)
    assert [items.index(s) for s in sel] == idx


def test_greedy_nodes_visited_sama_dengan_n():
    items = generate_items(9, seed=1)
    assert greedy.solve(items, 50)[3] == 9


def test_greedy_nodes_visited_n_juga_bila_ada_item_bernilai_nol():
    items = [{"name": "a", "cost": 1, "value": 0}, {"name": "b", "cost": 2, "value": 5},
             {"name": "c", "cost": 3, "value": 0}, {"name": "d", "cost": 1, "value": 2}]
    assert greedy.solve(items, 10)[3] == 4


@pytest.mark.parametrize("seed", range(400))
def test_greedy_acak_cocok_oracle_layak_dan_tidak_melebihi_optimal(seed):
    rnd = random.Random(seed)
    items = generate_items(rnd.randint(0, 14), seed=seed, cost_range=(0, 25), value_range=(0, 40))
    budget = rnd.randint(0, max(1, sum(i["cost"] for i in items)))
    res = greedy.solve(items, budget)
    check_consistent(items, budget, res)
    assert idx_of(items, res[0]) == greedy_oracle(items, budget)
    assert res[1] <= dp1d_value(items, budget)


def test_greedy_validasi_input():
    ok = [{"name": "A", "cost": 1, "value": 1}]
    with pytest.raises(ValueError):
        greedy.solve(ok, -1)
    with pytest.raises(TypeError):
        greedy.solve(ok, 2.0)
    with pytest.raises(TypeError):
        greedy.solve(None, 2)
    with pytest.raises(ValueError):
        greedy.solve([{"name": "A", "cost": 1}], 2)
    with pytest.raises(ValueError):
        greedy.solve([{"name": "A", "cost": -1, "value": 1}], 2)
    with pytest.raises(TypeError):
        greedy.solve([{"name": "A", "cost": 1, "value": 1.5}], 2)


# =====================================================================
#                                DP
# =====================================================================
def test_dp_contoh_buku_dan_sample():
    items = [{"name": "A", "cost": 10, "value": 60},
             {"name": "B", "cost": 20, "value": 100},
             {"name": "C", "cost": 30, "value": 120}]
    sel, val, cost, nodes = dp.solve(items, 50)
    assert {i["name"] for i in sel} == {"B", "C"} and (val, cost) == (220, 50)
    assert nodes == 3 * 51
    s = read_items(os.path.join(DATA_DIR, "sample_items.csv"))
    r = dp.solve(s, 5)
    assert r[1] == 7 and {i["name"] for i in r[0]} == {"Laptop", "Speaker"}


def test_dp_tabel_semantik():
    items = [{"name": "A", "cost": 2, "value": 3}, {"name": "B", "cost": 3, "value": 4}]
    t = dp.build_table(items, 5)
    assert len(t) == 3 and all(len(r) == 6 for r in t)
    assert t[0] == [0, -1, -1, -1, -1, -1]
    assert t[1] == [0, -1, 3, -1, -1, -1]
    assert t[2] == [0, -1, 3, 4, -1, 7]


def test_dp_kasus_tepi():
    assert dp.solve([], 7) == ([], 0, 0, 0)
    assert dp.solve([], 0) == ([], 0, 0, 0)
    it = [{"name": "A", "cost": 5, "value": 3}]
    assert dp.solve(it, 5)[:3] == (it, 3, 5)
    assert dp.solve(it, 4)[:3] == ([], 0, 0)
    assert dp.solve(it, 0)[:3] == ([], 0, 0)
    big = [{"name": str(i), "cost": 50 + i, "value": 10} for i in range(4)]
    assert dp.solve(big, 10)[:3] == ([], 0, 0)


def test_dp_item_gratis_dan_budget_nol():
    items = [{"name": "G1", "cost": 0, "value": 7}, {"name": "G2", "cost": 0, "value": 2},
             {"name": "X", "cost": 1, "value": 9}]
    sel, val, cost, _ = dp.solve(items, 0)
    assert {i["name"] for i in sel} == {"G1", "G2"} and (val, cost) == (9, 0)


def test_dp_tie_break_biaya_terkecil_kedua_urutan():
    a = [{"name": "Mahal", "cost": 10, "value": 5}, {"name": "Murah", "cost": 4, "value": 5}]
    b = list(reversed(a))
    for items in (a, b):
        sel, val, cost, _ = dp.solve(items, 10)
        assert [i["name"] for i in sel] == ["Murah"] and cost == 4


def test_dp_item_bernilai_nol_tidak_dibawa():
    items = [{"name": "Nol", "cost": 5, "value": 0}, {"name": "Ok", "cost": 5, "value": 4}]
    sel, val, cost, _ = dp.solve(items, 10)
    assert val == 4 and cost == 5


def test_dp_biaya_sama_semua():
    items = [{"name": str(i), "cost": 5, "value": v} for i, v in enumerate([3, 9, 4, 8])]
    assert dp.solve(items, 10)[:1][0] and dp.solve(items, 10)[1] == 17


def test_dp_input_tidak_diubah_urutan_output_sesuai_input():
    items = generate_items(14, seed=8)
    snap = copy.deepcopy(items)
    sel = dp.solve(items, generate_budget(items, 0.4))[0]
    assert items == snap
    idx = idx_of(items, sel)
    assert idx == sorted(idx)


@pytest.mark.parametrize("seed", range(400))
def test_dp_acak_sama_dengan_brute_force_nilai_dan_biaya(seed):
    rnd = random.Random(seed)
    items = generate_items(rnd.randint(0, 13), seed=seed, cost_range=(0, 30), value_range=(0, 60))
    budget = rnd.randint(0, max(1, sum(i["cost"] for i in items)))
    res = dp.solve(items, budget)
    ref = brute_force.solve(items, budget)
    check_consistent(items, budget, res)
    assert res[1] == ref[1], "nilai harus sama dengan brute force"
    assert res[2] == ref[2], "biaya (tie-break) harus sama dengan brute force"
    assert res[1] == dp1d_value(items, budget)


@pytest.mark.parametrize("seed", range(100))
def test_dp_acak_sama_dengan_combinations(seed):
    rnd = random.Random(5000 + seed)
    items = generate_items(rnd.randint(0, 10), seed=seed, cost_range=(1, 20), value_range=(1, 50))
    budget = rnd.randint(0, 120)
    res = dp.solve(items, budget)
    check_consistent(items, budget, res)
    assert res[1] == combos_value(items, budget)


def test_dp_instance_besar_vs_dp1d():
    for seed in range(5):
        items, budget = generate_instance(100, seed=seed, ratio=0.3)
        res = dp.solve(items, budget)
        check_consistent(items, budget, res)
        assert res[1] == dp1d_value(items, budget)


def test_dp_studi_kasus_kampus():
    items = read_items(os.path.join(DATA_DIR, "studi_kasus_kegiatan_kampus.csv"))
    res = dp.solve(items, 15000)
    ref = brute_force.solve(items, 15000)
    check_consistent(items, 15000, res)
    assert res[1] == ref[1] == 405 and res[2] == ref[2] == 15000


def test_dp_batas_memori_dan_validasi():
    items = generate_items(10, seed=1)
    with pytest.raises(ValueError):
        dp.solve(items, 10**9)
    with pytest.raises(ValueError):
        dp.solve(items, 100, max_cells=10)
    ok = [{"name": "A", "cost": 1, "value": 1}]
    with pytest.raises(ValueError):
        dp.solve(ok, -1)
    with pytest.raises(TypeError):
        dp.solve(ok, 1.5)
    with pytest.raises(TypeError):
        dp.solve("x", 1)
    with pytest.raises(ValueError):
        dp.solve([{"name": "A", "cost": 1}], 5)


# =====================================================================
#            EKSHAUSTIF: seluruh instance kecil, satu per satu
# =====================================================================
def _semua_instance(n, cost_max, value_max):
    pasangan = list(itertools.product(range(cost_max + 1), range(value_max + 1)))
    for kombinasi in itertools.product(pasangan, repeat=n):
        yield [{"name": f"i{k}", "cost": c, "value": v} for k, (c, v) in enumerate(kombinasi)]


@pytest.mark.parametrize("n,cmax,vmax,bmax", [(1, 4, 4, 6), (2, 3, 3, 7), (3, 3, 3, 8), (4, 2, 2, 8)])
def test_ekshaustif_dp_dan_greedy(n, cmax, vmax, bmax):
    jumlah = 0
    for items in _semua_instance(n, cmax, vmax):
        for budget in range(bmax + 1):
            jumlah += 1
            ref = brute_force.solve(items, budget)
            d = dp.solve(items, budget)
            assert (d[1], d[2]) == (ref[1], ref[2]), (items, budget)
            check_consistent(items, budget, d)
            g = greedy.solve(items, budget)
            check_consistent(items, budget, g)
            assert g[1] <= ref[1], (items, budget)
            assert idx_of(items, g[0]) == greedy_oracle(items, budget), (items, budget)
    assert jumlah > 0


# =====================================================================
#                    Hubungan Greedy vs DP / analisis
# =====================================================================
def test_dp_selalu_lebih_besar_sama_dengan_greedy():
    for seed in range(200):
        items, budget = generate_instance(random.Random(seed).randint(1, 25), seed=seed, ratio=0.5)
        assert dp.solve(items, budget)[1] >= greedy.solve(items, budget)[1]


def test_statistik_greedy():
    st = statistik_greedy(12, trials=60, seed=3)
    assert st["trials"] == 60 and 0 <= st["persen_optimal"] <= 100
    assert 0 < st["rasio_terburuk"] <= st["rata_rata_rasio"] <= 1.0
    assert statistik_greedy(12, trials=60, seed=3) == st          # deterministik
    # Greedy tidak selalu optimal: pada data acak ini harus ada yang gagal
    assert st["persen_optimal"] < 100

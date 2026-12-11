"""Pengujian modul Anggota 1: brute force, generator data, dan pembaca CSV.

Kebenaran brute force diverifikasi terhadap DUA pembanding independen:
  1. DP 0/1 knapsack (ditulis ulang di sini, terpisah dari kode kelompok),
  2. enumerasi itertools.combinations.
"""
import copy
import itertools
import os
import random

import pytest

from algorithms.brute_force import solve
from data.csv_io import read_items, write_items
from data.generator import generate_budget, generate_instance, generate_items

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


# ---------- pembanding independen ----------
def dp_optimal_value(items, budget):
    dp = [0] * (budget + 1)
    for it in items:
        c, v = it["cost"], it["value"]
        for w in range(budget, c - 1, -1):
            dp[w] = max(dp[w], dp[w - c] + v)
    return dp[budget]


def combos_optimal_value(items, budget):
    best = 0
    for r in range(len(items) + 1):
        for combo in itertools.combinations(items, r):
            if sum(i["cost"] for i in combo) <= budget:
                best = max(best, sum(i["value"] for i in combo))
    return best


def check_consistent(items, budget, result):
    """Hasil harus layak dan angka totalnya sesuai dengan item terpilih."""
    selected, value, cost, nodes = result
    assert cost <= budget
    assert cost == sum(i["cost"] for i in selected)
    assert value == sum(i["value"] for i in selected)
    ids = [id(i) for i in selected]
    assert len(ids) == len(set(ids)), "item terpilih ganda"
    assert all(any(s is i for i in items) for s in selected)
    assert nodes == 2 ** len(items)


# ---------- kasus klasik ----------
def test_contoh_sample_csv():
    items = read_items(os.path.join(DATA_DIR, "sample_items.csv"))
    res = solve(items, 5)
    assert res[1] == 7                         # Laptop + Speaker (biaya 5, nilai 7)
    assert {i["name"] for i in res[0]} == {"Laptop", "Speaker"}
    check_consistent(items, 5, res)


def test_kasus_greedy_gagal():
    # Rasio terbaik (A=6) memakan dana, padahal B+C = 100 + 100 > A + ...
    items = [{"name": "A", "cost": 10, "value": 60},
             {"name": "B", "cost": 20, "value": 100},
             {"name": "C", "cost": 30, "value": 120}]
    sel, val, cost, _ = solve(items, 50)
    assert val == 220 and cost == 50
    assert {i["name"] for i in sel} == {"B", "C"}


# ---------- kasus tepi ----------
def test_items_kosong():
    assert solve([], 100) == ([], 0, 0, 1)


def test_budget_nol():
    items = [{"name": "A", "cost": 1, "value": 5}]
    assert solve(items, 0)[:3] == ([], 0, 0)


def test_budget_nol_item_gratis_tetap_diambil():
    items = [{"name": "Gratis", "cost": 0, "value": 7},
             {"name": "Mahal", "cost": 1, "value": 9}]
    sel, val, cost, _ = solve(items, 0)
    assert val == 7 and cost == 0 and [i["name"] for i in sel] == ["Gratis"]


def test_item_tunggal_muat_dan_tidak_muat():
    it = [{"name": "A", "cost": 5, "value": 3}]
    assert solve(it, 5)[1] == 3
    assert solve(it, 4)[1] == 0


def test_semua_item_melebihi_anggaran():
    items = [{"name": str(i), "cost": 50 + i, "value": 10} for i in range(5)]
    assert solve(items, 10)[:3] == ([], 0, 0)


def test_semua_item_muat():
    items = generate_items(8, seed=1)
    budget = sum(i["cost"] for i in items)
    sel, val, cost, _ = solve(items, budget)
    assert len(sel) == 8 and val == sum(i["value"] for i in items)


def test_biaya_sama_semua():
    items = [{"name": str(i), "cost": 5, "value": v} for i, v in enumerate([3, 9, 4, 8])]
    sel, val, cost, _ = solve(items, 10)
    assert val == 17 and cost == 10          # nilai 9 + 8


def test_nilai_nol_tidak_dipilih_jika_ada_tie():
    # Tie-break: nilai sama -> biaya lebih kecil, sehingga item bernilai 0 tidak dibawa.
    items = [{"name": "Sia-sia", "cost": 5, "value": 0},
             {"name": "Bagus", "cost": 5, "value": 4}]
    sel, val, cost, _ = solve(items, 10)
    assert val == 4 and cost == 5


def test_tie_break_biaya_lebih_kecil():
    items = [{"name": "Mahal", "cost": 10, "value": 5},
             {"name": "Murah", "cost": 4, "value": 5}]
    sel, val, cost, _ = solve(items, 10)
    assert [i["name"] for i in sel] == ["Murah"] and cost == 4


def test_tie_break_biaya_lebih_kecil_urutan_terbalik():
    # Item murah muncul DULU di input; harus tetap menang atas yang mahal.
    items = [{"name": "Murah", "cost": 4, "value": 5},
             {"name": "Mahal", "cost": 10, "value": 5}]
    sel, val, cost, _ = solve(items, 10)
    assert [i["name"] for i in sel] == ["Murah"] and cost == 4


def test_urutan_selected_mengikuti_urutan_input():
    items = generate_items(10, seed=3)
    sel = solve(items, generate_budget(items, 0.6))[0]
    idx = [items.index(s) for s in sel]
    assert idx == sorted(idx)


def test_input_tidak_diubah():
    items = generate_items(10, seed=4)
    snapshot = copy.deepcopy(items)
    solve(items, 100)
    assert items == snapshot


# ---------- kebenaran vs pembanding independen ----------
@pytest.mark.parametrize("seed", range(300))
def test_acak_sama_dengan_dp(seed):
    rnd = random.Random(seed)
    n = rnd.randint(0, 12)
    items = generate_items(n, seed=seed, cost_range=(0, 30), value_range=(0, 60))
    budget = rnd.randint(0, max(1, sum(i["cost"] for i in items)))
    res = solve(items, budget)
    check_consistent(items, budget, res)
    assert res[1] == dp_optimal_value(items, budget)


@pytest.mark.parametrize("seed", range(100))
def test_acak_sama_dengan_combinations(seed):
    rnd = random.Random(1000 + seed)
    n = rnd.randint(0, 10)
    items = generate_items(n, seed=seed, cost_range=(1, 20), value_range=(1, 50))
    budget = rnd.randint(0, 120)
    res = solve(items, budget)
    check_consistent(items, budget, res)
    assert res[1] == combos_optimal_value(items, budget)


def test_n_besar_20_sama_dengan_dp():
    items, budget = generate_instance(20, seed=42, ratio=0.4)
    res = solve(items, budget)
    check_consistent(items, budget, res)
    assert res[1] == dp_optimal_value(items, budget)


# ---------- validasi input ----------
def test_validasi_input():
    ok = [{"name": "A", "cost": 1, "value": 1}]
    with pytest.raises(ValueError):
        solve(ok, -1)
    with pytest.raises(TypeError):
        solve(ok, 1.5)
    with pytest.raises(TypeError):
        solve("bukan list", 5)
    with pytest.raises(ValueError):
        solve([{"name": "A", "cost": -1, "value": 1}], 5)
    with pytest.raises(ValueError):
        solve([{"name": "A", "cost": 1}], 5)
    with pytest.raises(TypeError):
        solve([{"name": "A", "cost": 1.5, "value": 1}], 5)


def test_batas_n():
    items = generate_items(26, seed=1)
    with pytest.raises(ValueError):
        solve(items, 100)


# ---------- generator ----------
def test_generator_deterministik_dengan_seed():
    assert generate_items(15, seed=7) == generate_items(15, seed=7)
    assert generate_items(15, seed=7) != generate_items(15, seed=8)


def test_generator_jumlah_dan_rentang():
    items = generate_items(50, seed=1, cost_range=(5, 9), value_range=(10, 12))
    assert len(items) == 50
    assert all(5 <= i["cost"] <= 9 and 10 <= i["value"] <= 12 for i in items)
    assert len({i["name"] for i in items}) == 50          # nama unik


def test_generator_n_nol_dan_validasi():
    assert generate_items(0) == []
    with pytest.raises(ValueError):
        generate_items(-1)
    with pytest.raises(ValueError):
        generate_items(5, cost_range=(10, 1))
    with pytest.raises(ValueError):
        generate_budget([], ratio=0)


def test_generate_budget_rasio():
    items = [{"name": "a", "cost": 10, "value": 1}, {"name": "b", "cost": 30, "value": 1}]
    assert generate_budget(items, 0.5) == 20
    assert generate_budget(items, 1) == 40


# ---------- CSV ----------
def test_csv_roundtrip(tmp_path):
    items = generate_items(25, seed=9)
    p = tmp_path / "x.csv"
    write_items(p, items)
    assert read_items(p) == items


def test_csv_toleran_spasi_bom_dan_baris_kosong(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("\ufeffName , Cost,Value\n Buku , 5 , 7\n\n,,\nPena,2,3\n", encoding="utf-8")
    assert read_items(p) == [{"name": "Buku", "cost": 5, "value": 7},
                             {"name": "Pena", "cost": 2, "value": 3}]


@pytest.mark.parametrize("isi", [
    "name,cost\nA,1\n",                 # kolom value hilang
    "name,cost,value\nA,x,1\n",         # bukan angka
    "name,cost,value\nA,1,2.5\n",       # desimal
    "name,cost,value\nA,-1,2\n",        # negatif
    "name,cost,value\n,1,2\n",          # nama kosong
    "",                                  # file kosong
])
def test_csv_tidak_valid(tmp_path, isi):
    p = tmp_path / "bad.csv"
    p.write_text(isi, encoding="utf-8")
    with pytest.raises(ValueError):
        read_items(p)


def test_file_data_bawaan_valid_dan_terselesaikan():
    for fname, budget, harapan_n in (("sample_items.csv", 5, 5),
                                     ("studi_kasus_kegiatan_kampus.csv", 15000, 15)):
        items = read_items(os.path.join(DATA_DIR, fname))
        assert len(items) == harapan_n
        res = solve(items, budget)
        check_consistent(items, budget, res)
        assert res[1] == dp_optimal_value(items, budget)

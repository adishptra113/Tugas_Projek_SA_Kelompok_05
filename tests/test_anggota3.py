"""Pengujian Anggota 3: Backtracking dan Branch and Bound.

Pembanding: DP (acuan kebenaran) dan Brute Force. Yang dibandingkan adalah NILAI dan BIAYA
(aturan tie-break kelompok), bukan himpunan item.
"""
import copy
import itertools
import random

import pytest

from algorithms import backtracking, branch_and_bound, brute_force, dp
from algorithms.limits import NodeLimitExceeded
from data.generator import generate_instance, generate_items

MODULES = [backtracking, branch_and_bound]


def _it(name, cost, value):
    return {"name": name, "cost": cost, "value": value}


def _check(selected, value, cost, budget):
    assert sum(i["value"] for i in selected) == value
    assert sum(i["cost"] for i in selected) == cost
    assert cost <= budget


@pytest.mark.parametrize("mod", MODULES)
def test_sama_dengan_dp_dan_brute_force_acak(mod):
    for seed in range(60):
        n = random.Random(seed).randint(0, 14)
        items, budget = generate_instance(n, seed=seed, ratio=random.Random(seed).choice([0.2, 0.5, 0.9, 1.0]))
        sel, v, c, nodes = mod.solve(items, budget)
        _, dv, dc, _ = dp.solve(items, budget)
        _, bv, bc, _ = brute_force.solve(items, budget)
        assert (v, c) == (dv, dc) == (bv, bc), (mod.__name__, seed)
        _check(sel, v, c, budget)
        assert nodes >= 1


@pytest.mark.parametrize("mod", MODULES)
def test_ekshaustif_instance_kecil(mod):
    """Semua kombinasi biaya/nilai kecil (termasuk 0) untuk 3 item, semua anggaran 0..8."""
    vals = [0, 1, 2, 3]
    for combo in itertools.product(itertools.product(vals, vals), repeat=3):
        items = [_it(f"I{k}", c, v) for k, (c, v) in enumerate(combo)]
        for budget in (0, 1, 3, 5, 8):
            _, v, c, _ = mod.solve(items, budget)
            _, dv, dc, _ = dp.solve(items, budget)
            assert (v, c) == (dv, dc), (combo, budget)


@pytest.mark.parametrize("mod", MODULES)
def test_kasus_tepi(mod):
    assert mod.solve([], 10) == ([], 0, 0, 1)                       # tanpa item
    items = [_it("A", 5, 10)]
    assert mod.solve(items, 0)[1:3] == (0, 0)                        # anggaran 0
    assert mod.solve(items, 5)[1:3] == (10, 5)                       # item tunggal pas
    assert mod.solve(items, 4)[:3] == ([], 0, 0)                     # item tunggal tidak muat
    semua_mahal = [_it("A", 50, 9), _it("B", 60, 8)]
    assert mod.solve(semua_mahal, 10)[:3] == ([], 0, 0)              # semua melebihi anggaran
    gratis = [_it("G", 0, 7), _it("H", 0, 0), _it("A", 3, 5)]
    sel, v, c, _ = mod.solve(gratis, 0)                              # biaya 0 diambil, nilai 0 tidak
    assert (v, c) == (7, 0) and [i["name"] for i in sel] == ["G"]


@pytest.mark.parametrize("mod", MODULES)
def test_kasus_greedy_gagal(mod):
    items = [_it("A", 10, 60), _it("B", 20, 100), _it("C", 30, 120)]
    assert mod.solve(items, 50)[1:3] == (220, 50)


@pytest.mark.parametrize("mod", MODULES)
def test_input_tidak_diubah_dan_item_asli_dikembalikan(mod):
    items, budget = generate_instance(12, seed=4)
    salinan = copy.deepcopy(items)
    sel, *_ = mod.solve(items, budget)
    assert items == salinan
    assert all(any(s is it for it in items) for s in sel)            # objek yang sama
    urutan = [items.index(s) for s in sel]
    assert urutan == sorted(urutan)                                  # urutan input


@pytest.mark.parametrize("mod", MODULES)
def test_validasi_input(mod):
    with pytest.raises(ValueError):
        mod.solve([_it("A", -1, 1)], 5)
    with pytest.raises(ValueError):
        mod.solve([_it("A", 1, 1)], -5)
    with pytest.raises(TypeError):
        mod.solve([_it("A", 1.5, 1)], 5)
    with pytest.raises(TypeError):
        mod.solve([_it("A", 1, 1)], "5")


@pytest.mark.parametrize("mod", MODULES)
def test_max_nodes(mod):
    items, budget = generate_instance(20, seed=1)
    with pytest.raises(NodeLimitExceeded):
        mod.solve(items, budget, max_nodes=5) if mod is backtracking else mod.solve(
            generate_items(40, seed=2, cost_range=(10, 12), value_range=(10, 12)), 200, max_nodes=5)


def test_nodes_visited_backtracking_pohon_penuh():
    """Anggaran melimpah -> tidak ada pemangkasan -> 2^(n+1) - 1 node."""
    items = generate_items(8, seed=1)
    budget = sum(i["cost"] for i in items)
    assert backtracking.solve(items, budget)[3] == 2 ** 9 - 1


def test_nodes_visited_backtracking_terpangkas_anggaran():
    items = [_it("A", 5, 1), _it("B", 5, 1), _it("C", 5, 1)]
    # anggaran 5: AMBIL hanya boleh satu item. Node: akar + ... dihitung manual.
    # akar(1) -> A ambil: (1) -> B ambil terpangkas; B tidak: C ambil terpangkas, C tidak (3 node level1-3)
    # hitung otomatis lewat pembanding sederhana di bawah
    def hitung(i, sisa):
        total = 1
        if i == len(items):
            return total
        if items[i]["cost"] <= sisa:
            total += hitung(i + 1, sisa - items[i]["cost"])
        return total + hitung(i + 1, sisa)
    assert backtracking.solve(items, 5)[3] == hitung(0, 5)


def test_bnb_tidak_lebih_banyak_node_dari_backtracking_dan_jauh_lebih_sedikit():
    total_bt = total_bb = 0
    for seed in range(20):
        items, budget = generate_instance(16, seed=seed)
        total_bt += backtracking.solve(items, budget)[3]
        total_bb += branch_and_bound.solve(items, budget)[3]
    assert total_bb * 10 < total_bt


def test_bnb_n_besar_cepat_dan_sama_dengan_dp():
    items, budget = generate_instance(100, seed=7)
    _, v, c, nodes = branch_and_bound.solve(items, budget)
    _, dv, dc, _ = dp.solve(items, budget)
    assert (v, c) == (dv, dc)
    assert nodes < 100000


def test_bnb_rekursi_dalam_tidak_crash():
    items = [_it(f"I{k}", 1, 1) for k in range(1500)]
    _, v, c, _ = branch_and_bound.solve(items, 1500)
    assert (v, c) == (1500, 1500)

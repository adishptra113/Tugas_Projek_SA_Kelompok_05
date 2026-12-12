"""Pengujian main.py (penggabungan semua algoritma)."""
import os

import pytest

import main
from algorithms import brute_force, dp, greedy
from data.generator import generate_instance

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def test_muat_algoritma_hanya_yang_ada():
    nama = [n for n, _ in main.muat_algoritma()]
    assert nama[:3] == ["Brute Force", "Greedy", "DP 0/1 Knapsack"]


def test_bandingkan_semua_optimal_sama():
    items, budget = generate_instance(14, seed=3)
    hasil = main.bandingkan(items, budget)
    by = {h["nama"]: h for h in hasil}
    assert by["Brute Force"]["value"] == by["DP 0/1 Knapsack"]["value"]
    assert by["Brute Force"]["cost"] == by["DP 0/1 Knapsack"]["cost"]
    assert by["Greedy"]["value"] <= by["DP 0/1 Knapsack"]["value"]
    assert main.nilai_optimal(hasil) == by["DP 0/1 Knapsack"]["value"]


def test_brute_force_dilewati_bila_n_besar():
    items, budget = generate_instance(30, seed=1)
    hasil = main.bandingkan(items, budget, [("Brute Force", brute_force), ("Greedy", greedy), ("DP 0/1 Knapsack", dp)])
    assert "dilewati" in hasil[0] and "value" in hasil[1] and "value" in hasil[2]


def test_main_csv_studi_kasus(capsys):
    csv = os.path.join(DATA_DIR, "studi_kasus_kegiatan_kampus.csv")
    assert main.main(["--csv", csv, "--budget", "15000", "--detail"]) == 0
    out = capsys.readouterr().out
    assert "Brute Force" in out and "DP 0/1 Knapsack" in out and "405" in out
    assert "Seminar Nasional" in out


def test_main_acak_default(capsys):
    assert main.main(["--n", "10", "--seed", "1"]) == 0
    out = capsys.readouterr().out
    assert "optimal" in out and "Greedy" in out


def test_main_csv_tanpa_budget_error():
    with pytest.raises(SystemExit):
        main.main(["--csv", os.path.join(DATA_DIR, "sample_items.csv")])


def test_main_greedy_ditandai_suboptimal_pada_kasus_gagal(tmp_path, capsys):
    p = tmp_path / "gagal.csv"
    p.write_text("name,cost,value\nA,10,60\nB,20,100\nC,30,120\n")
    main.main(["--csv", str(p), "--budget", "50"])
    out = capsys.readouterr().out
    assert "SUBOPTIMAL (-60)" in out


def test_main_memuat_backtracking_dan_bnb_semua_optimal_sama():
    nama = [n for n, _ in main.muat_algoritma()]
    assert nama == ["Brute Force", "Greedy", "DP 0/1 Knapsack", "Backtracking", "Branch and Bound"]
    items, budget = generate_instance(14, seed=3)
    by = {h["nama"]: h for h in main.bandingkan(items, budget)}
    for n in ("Backtracking", "Branch and Bound"):
        assert (by[n]["value"], by[n]["cost"]) == (by["DP 0/1 Knapsack"]["value"], by["DP 0/1 Knapsack"]["cost"])


def test_backtracking_dilewati_bila_node_melewati_batas(monkeypatch):
    monkeypatch.setattr(main, "BATAS_NODE", 1000)
    items, budget = generate_instance(30, seed=1)
    by = {h["nama"]: h for h in main.bandingkan(items, budget)}
    assert "dilewati" in by["Backtracking"]
    assert "value" in by["Branch and Bound"]

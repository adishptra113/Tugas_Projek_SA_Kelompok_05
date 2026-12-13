"""Pengujian lintas algoritma dan integrasi (Anggota 5)."""
import pytest

import main
from algorithms import backtracking, branch_and_bound, brute_force, dp, greedy
from data.generator import generate_instance

OPTIMAL = [brute_force, dp, backtracking, branch_and_bound]
SEMUA = OPTIMAL + [greedy]


def item(name, cost, value):
    return {"name": name, "cost": cost, "value": value}


def periksa_kontrak(modul, items, budget):
    selected, value, cost, nodes = modul.solve(items, budget)
    assert all(it in items for it in selected)
    assert len({id(it) for it in selected}) == len(selected)
    assert value == sum(it["value"] for it in selected)
    assert cost == sum(it["cost"] for it in selected) <= budget
    assert nodes >= 0
    return value, cost


@pytest.mark.parametrize("seed", range(20))
@pytest.mark.parametrize("ratio", [0.2, 0.5, 0.9])
def test_algoritma_optimal_bernilai_sama(seed, ratio):
    items, budget = generate_instance(12, seed=seed, ratio=ratio)
    hasil = {periksa_kontrak(m, items, budget) for m in OPTIMAL}
    assert len(hasil) == 1
    assert periksa_kontrak(greedy, items, budget)[0] <= hasil.pop()[0]


@pytest.mark.parametrize("modul", SEMUA)
@pytest.mark.parametrize("items, budget, harapan", [
    ([item("A", 3, 4), item("B", 2, 3)], 0, (0, 0)),
    ([item("A", 3, 4)], 3, (4, 3)),
    ([item("A", 3, 4)], 2, (0, 0)),
    ([item("A", 30, 4), item("B", 20, 3)], 10, (0, 0)),
    ([], 10, (0, 0)),
    ([item("Gratis", 0, 5)], 0, (5, 0)),
])
def test_kasus_tepi(modul, items, budget, harapan):
    assert periksa_kontrak(modul, items, budget) == harapan


@pytest.mark.parametrize("modul", SEMUA)
def test_anggaran_negatif_ditolak(modul):
    with pytest.raises(ValueError):
        modul.solve([item("A", 1, 1)], -1)


def test_anggaran_besar_hanya_dp_yang_dilewati():
    items = [item("A", 4_500_000, 90), item("B", 2_500_000, 70)]
    hasil = {h["nama"]: h for h in main.bandingkan(items, 15_000_000)}
    assert "dilewati" in hasil["DP 0/1 Knapsack"]
    assert hasil["Branch and Bound"]["value"] == 160


def test_tanpa_algoritma_optimal_tidak_ada_acuan(capsys):
    hasil = main.bandingkan([item("A", 1, 1)], 1, [("Greedy", greedy)])
    assert main.nilai_optimal(hasil) is None
    main.cetak_tabel(hasil, None)
    assert "tanpa acuan optimal" in capsys.readouterr().out


def test_csv_rusak_memberi_pesan(tmp_path, capsys):
    p = tmp_path / "rusak.csv"
    p.write_text("nama,harga\nA,1\n")
    with pytest.raises(SystemExit):
        main.main(["--csv", str(p), "--budget", "5"])
    assert "Kolom CSV hilang" in capsys.readouterr().err

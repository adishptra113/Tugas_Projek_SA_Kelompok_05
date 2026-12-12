"""Pengujian modul benchmark (Anggota 4) - ukuran kecil agar cepat."""
import csv
import os

import pytest

from algorithms import backtracking, brute_force, dp
from benchmark import runner
from data.generator import generate_instance


@pytest.fixture(scope="module")
def mentah():
    return runner.jalankan_eksperimen([8, 12, 40], repeats=2, node_limit=2000, bf_max_n=12, mem_repeats=1)


def test_satu_baris_per_n_ulangan_algoritma(mentah):
    assert len(mentah) == 3 * 2 * 5
    assert {b["algoritma"] for b in mentah} == set(runner.NAMA_ALGORITMA)


def test_status_skip_dan_dnf(mentah):
    status = {(b["n"], b["algoritma"]): b["status"] for b in mentah}
    assert status[(40, "Brute Force")] == "SKIP"          # n > bf_max_n
    assert status[(40, "Backtracking")] == "DNF"          # melewati node_limit=2000
    assert status[(8, "Backtracking")] == "OK"
    assert status[(40, "Branch and Bound")] == "OK"


def test_algoritma_optimal_sama_dengan_dp(mentah):
    assert runner.periksa_kebenaran(mentah) == []
    for b in mentah:
        if b["status"] == "OK" and b["algoritma"] == "Greedy":
            assert b["nilai"] <= b["nilai_dp"]


def test_waktu_dan_memori_terukur(mentah):
    for b in mentah:
        if b["status"] == "OK":
            assert b["waktu_s"] > 0 and b["nodes"] >= 1
    assert any(b["memori_kib"] and b["memori_kib"] > 0 for b in mentah)
    dnf = [b for b in mentah if b["status"] == "DNF"]
    assert dnf and all(b["waktu_s"] and b["waktu_s"] > 0 for b in dnf)


def test_ringkas_rata_rata_dan_status(mentah):
    ring = {(r["n"], r["algoritma"]): r for r in runner.ringkas(mentah)}
    assert ring[(40, "Brute Force")]["status"] == "SKIP"
    assert ring[(40, "Backtracking")]["status"].startswith("DNF")
    assert ring[(40, "Backtracking")]["waktu_dnf_rata2_s"] > 0
    r = ring[(12, "DP 0/1 Knapsack")]
    xs = [b["waktu_s"] for b in mentah if b["n"] == 12 and b["algoritma"] == "DP 0/1 Knapsack"]
    assert r["waktu_rata2_s"] == pytest.approx(sum(xs) / len(xs))
    assert r["persen_optimal_rata2"] == pytest.approx(100.0)


def test_ukur_waktu_dan_memori():
    items, budget = generate_instance(12, seed=1)
    detik, hasil = runner.ukur_waktu(brute_force, items, budget)
    assert detik > 0 and hasil[1:3] == dp.solve(items, budget)[1:3]
    kib = runner.ukur_memori_kib(dp, items, budget)
    assert kib > 0
    # tracemalloc harus mati lagi setelah pengukuran
    import tracemalloc
    assert not tracemalloc.is_tracing()
    # memori DP (tabel O(n x W)) harus lebih besar daripada Backtracking (O(n))
    assert kib > runner.ukur_memori_kib(backtracking, items, budget)


def test_batas_brute_force_naik_dua_kali_tiap_n():
    baris, batas = runner.cari_batas_brute_force(batas_detik=0.01, n_awal=8, n_maks=18, repeats=1)
    assert batas is not None and batas > 8
    ukur = [b for b in baris if b["jenis"] == "terukur"]
    assert ukur[-1]["praktis"] == "tidak" and all(b["praktis"] == "ya" for b in ukur[:-1])
    kira = [b for b in baris if b["jenis"] == "perkiraan"]
    assert kira and kira[0]["waktu_s"] == pytest.approx(ukur[-1]["waktu_s"] * 2 ** (kira[0]["n"] - ukur[-1]["n"]))


def test_pemangkasan_bnb_jauh_lebih_efektif():
    rows = runner.eksperimen_pemangkasan([8, 12], repeats=2)
    for r in rows:
        assert r["node_bnb"] < r["node_backtracking"] <= r["node_pohon_penuh"]
        assert r["pangkas_bnb_persen"] > r["pangkas_backtracking_persen"]


def test_jalankan_semua_menulis_csv_dan_png(tmp_path):
    out = str(tmp_path / "hasil")
    runner.jalankan_semua(out, ukuran=[8, 10], repeats=2, bf_max_n=12, ukuran_pemangkasan=[8, 10],
                          node_limit=100000, log=lambda *_: None)
    for f in ("hasil_mentah.csv", "ringkasan.csv", "perbandingan_nilai.csv", "batas_brute_force.csv",
              "pemangkasan_bt_vs_bnb.csv", "grafik_waktu_vs_n.png", "grafik_memori_vs_n.png",
              "grafik_node_vs_n.png", "grafik_batas_brute_force.png", "grafik_pemangkasan_bt_vs_bnb.png"):
        assert os.path.getsize(os.path.join(out, f)) > 0, f
    with open(os.path.join(out, "perbandingan_nilai.csv"), newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert {"n", "algoritma", "nilai_rata2", "persen_optimal_rata2"} <= set(rows[0])


def test_cli_cepat(tmp_path, capsys):
    assert runner.main(["--cepat", "--n", "8", "10", "--out", str(tmp_path), "--no-plot"]) == 0
    assert (tmp_path / "ringkasan.csv").exists()

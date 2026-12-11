"""Kasus ketika Greedy gagal optimal + alat bantu analisis untuk laporan."""
import random

from . import dp, greedy
from data.generator import generate_instance

# Setiap kasus: (judul, items, budget, penjelasan)
CONTOH_KASUS = [
    (
        "Klasik: rasio terbaik memblokir kombinasi terbaik",
        [{"name": "A", "cost": 10, "value": 60},
         {"name": "B", "cost": 20, "value": 100},
         {"name": "C", "cost": 30, "value": 120}],
        50,
        "Greedy mengambil A lalu B (biaya 30, nilai 160); C tidak muat. "
        "Optimal adalah B+C (biaya 50, nilai 220).",
    ),
    (
        "Item murah berrasio tinggi menghabiskan ruang item besar",
        [{"name": "Kecil", "cost": 1, "value": 2},
         {"name": "Besar", "cost": 100, "value": 199}],
        100,
        "Greedy mengambil Kecil (rasio 2) sehingga Besar (rasio 1,99) tidak muat: nilai 2. "
        "Optimal mengambil Besar saja: nilai 199.",
    ),
    (
        "Dana tersisa tidak terpakai",
        [{"name": "P", "cost": 6, "value": 7},
         {"name": "Q", "cost": 5, "value": 5},
         {"name": "R", "cost": 5, "value": 5}],
        10,
        "Greedy mengambil P (rasio 1,17), sisa dana 4 tidak cukup untuk Q/R: nilai 7. "
        "Optimal mengambil Q+R: nilai 10.",
    ),
]


def jalankan_contoh():
    """Mengembalikan daftar hasil perbandingan Greedy vs DP untuk setiap contoh."""
    hasil = []
    for judul, items, budget, penjelasan in CONTOH_KASUS:
        g = greedy.solve(items, budget)
        d = dp.solve(items, budget)
        hasil.append({
            "judul": judul, "budget": budget, "penjelasan": penjelasan,
            "greedy_value": g[1], "optimal_value": d[1],
            "greedy_items": [i["name"] for i in g[0]],
            "optimal_items": [i["name"] for i in d[0]],
        })
    return hasil


def statistik_greedy(n, trials=200, seed=0, ratio=0.5, **kwargs):
    """Seberapa sering Greedy optimal pada data acak? (untuk grafik/analisis laporan)

    Mengembalikan dict: persen_optimal, rata_rata_rasio (nilai greedy / nilai optimal),
    rasio_terburuk.
    """
    rnd = random.Random(seed)
    optimal = 0
    rasio = []
    for _ in range(trials):
        items, budget = generate_instance(n, seed=rnd.randrange(10**9), ratio=ratio, **kwargs)
        g = greedy.solve(items, budget)[1]
        o = dp.solve(items, budget)[1]
        if g == o:
            optimal += 1
        rasio.append(1.0 if o == 0 else g / o)
    return {
        "n": n, "trials": trials,
        "persen_optimal": 100.0 * optimal / trials,
        "rata_rata_rasio": sum(rasio) / trials,
        "rasio_terburuk": min(rasio),
    }

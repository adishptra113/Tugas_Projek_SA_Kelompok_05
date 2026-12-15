"""Lapisan layanan Python untuk menghubungkan semua modul Knapsack Planner ke antarmuka web."""
import csv
from fractions import Fraction
import io
import math
import os
import tempfile
import time

from PIL import Image

import main
from algorithms import backtracking, branch_and_bound, brute_force, dp, greedy, greedy_failure
from algorithms.limits import NodeLimitExceeded
from benchmark import runner as bench_runner
from data.csv_io import REQUIRED as CSV_COLUMNS, read_items, write_items
from data.generator import generate_instance

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
BENCH_DIR = os.path.join(ROOT_DIR, "benchmark", "hasil")
DOCS_DIR = os.path.join(ROOT_DIR, "docs")

ALGO_META = [
    {
        "key": "brute_force",
        "name": "Brute Force",
        "module": brute_force,
        "complexity": "Waktu O(2^n), Ruang O(n)",
        "optimal": True,
        "author": "Anggota 1 - Adi Saputra",
        "summary": "Memeriksa seluruh 2^n subset menggunakan enumerasi Gray code.",
    },
    {
        "key": "greedy",
        "name": "Greedy",
        "module": greedy,
        "complexity": "Waktu O(n log n), Ruang O(n)",
        "optimal": False,
        "author": "Anggota 2 - Adi Saputra",
        "summary": "Mengurutkan rasio nilai/biaya eksak (Fraction) menurun, lalu mengambil yang muat.",
    },
    {
        "key": "dp",
        "name": "DP 0/1 Knapsack",
        "module": dp,
        "complexity": "Waktu & Ruang O(n x W)",
        "optimal": True,
        "author": "Anggota 2 - Adi Saputra",
        "summary": "Menyusun tabel biaya tepat dp[i][c] lalu melakukan penelusuran balik.",
    },
    {
        "key": "backtracking",
        "name": "Backtracking",
        "module": backtracking,
        "complexity": "Waktu O(2^n), Ruang O(n)",
        "optimal": True,
        "author": "Anggota 3 - Muhammad Faisal Annaafi",
        "summary": "DFS pohon keputusan biner dengan pemangkasan cabang yang melebihi anggaran.",
    },
    {
        "key": "branch_and_bound",
        "name": "Branch and Bound",
        "module": branch_and_bound,
        "complexity": "Terburuk O(n . 2^n), Praktik sangat cepat",
        "optimal": True,
        "author": "Anggota 3 - Muhammad Faisal Annaafi",
        "summary": "Memangkas cabang memakai batas atas knapsack pecahan dan memprioritaskan cabang ambil.",
    },
]

ALGO_BY_KEY = {m["key"]: m for m in ALGO_META}

DOC_FILES = [
    {"slug": "laporan_lengkap", "title": "Laporan Lengkap Kelompok 05", "path": os.path.join(DOCS_DIR, "laporan_lengkap.md")},
    {"slug": "draf_anggota3", "title": "Draf Anggota 3: Backtracking & B&B", "path": os.path.join(DOCS_DIR, "draf_anggota3_backtracking_bnb.md")},
    {"slug": "draf_anggota4", "title": "Draf Anggota 4: Hasil Eksperimen", "path": os.path.join(DOCS_DIR, "draf_anggota4_hasil_eksperimen.md")},
    {"slug": "draf_anggota5", "title": "Draf Anggota 5: Kesimpulan & Demo", "path": os.path.join(DOCS_DIR, "draf_anggota5_kesimpulan.md")},
    {"slug": "readme", "title": "README Proyek", "path": os.path.join(ROOT_DIR, "README.md")},
]

PNG_INFO = [
    ("grafik_waktu_vs_n.png", "Waktu Eksekusi vs Jumlah Item (n)"),
    ("grafik_memori_vs_n.png", "Puncak Memori vs Jumlah Item (n)"),
    ("grafik_node_vs_n.png", "Node/Langkah Dikunjungi vs n"),
    ("grafik_batas_brute_force.png", "Batas Praktis Brute Force"),
    ("grafik_pemangkasan_bt_vs_bnb.png", "Efektivitas Pemangkasan BT vs B&B"),
]

TEAM_MEMBERS = [
    {"role": "Anggota 1", "name": "Adi Saputra", "files": "algorithms/brute_force.py, data/*"},
    {"role": "Anggota 2", "name": "Adi Saputra", "files": "algorithms/greedy.py, dp.py, greedy_failure.py, common.py"},
    {"role": "Anggota 3", "name": "Muhammad Faisal Annaafi", "files": "algorithms/backtracking.py, branch_and_bound.py, limits.py"},
    {"role": "Anggota 4", "name": "Bg Dwi A", "files": "benchmark/runner.py, grafik.py, benchmark/hasil/*"},
    {"role": "Anggota 5", "name": "Nabil Putra Hudaya", "files": "ui/app.py, main.py, tests/test_algorithms.py, tests/test_ui.py"},
]


def _enrich_item(it: dict) -> dict:
    cost = int(it["cost"])
    value = int(it["value"])
    ratio_num = None if cost == 0 else round(value / cost, 4)
    ratio_text = "Tak hingga" if cost == 0 and value > 0 else ("0" if cost == 0 else str(Fraction(value, cost)))
    return {
        "name": str(it["name"]),
        "cost": cost,
        "value": value,
        "ratio": ratio_num,
        "ratio_text": ratio_text,
    }


def _normalize_items(raw_items: list) -> list[dict]:
    if not isinstance(raw_items, list):
        raise ValueError("Daftar item harus berupa array.")
    cleaned = []
    for idx, row in enumerate(raw_items, start=1):
        name = str(row.get("name", "")).strip()
        if not name:
            raise ValueError(f"Item ke-{idx}: nama tidak boleh kosong.")
        try:
            cost_f = float(row.get("cost"))
            val_f = float(row.get("value"))
        except (TypeError, ValueError):
            raise ValueError(f"Item '{name}': biaya dan nilai harus berupa angka bulat.")
        if cost_f < 0 or val_f < 0 or not cost_f.is_integer() or not val_f.is_integer():
            raise ValueError(f"Item '{name}': biaya dan nilai harus bilangan bulat minimal 0.")
        cleaned.append({"name": name, "cost": int(cost_f), "value": int(val_f)})
    return cleaned


def load_default_scenarios() -> list[dict]:
    """Memuat skenario bawaan dari folder data/ dan contoh kasus Greedy gagal."""
    kampus = read_items(os.path.join(DATA_DIR, "studi_kasus_kegiatan_kampus.csv"))
    contoh = read_items(os.path.join(DATA_DIR, "sample_items.csv"))
    acak_items, acak_budget = generate_instance(15, seed=42, ratio=0.5)

    scenarios = [
        {
            "id": "studi-kampus",
            "name": "Studi Kasus Kegiatan Kampus",
            "source": "data/studi_kasus_kegiatan_kampus.csv",
            "unit": "ribu Rp",
            "budget": 15000,
            "description": "15 usulan kegiatan organisasi kampus dengan anggaran Rp15.000.000 (ditulis 15.000 ribu Rp).",
            "items": [_enrich_item(it) for it in kampus],
        },
        {
            "id": "contoh-kecil",
            "name": "Contoh Kecil (sample_items)",
            "source": "data/sample_items.csv",
            "unit": "unit",
            "budget": 5,
            "description": "Dataset ringkas 5 barang untuk verifikasi cepat dan visualisasi tabel DP penuh.",
            "items": [_enrich_item(it) for it in contoh],
        },
        {
            "id": "data-acak-15",
            "name": "Data Acak (n=15, seed=42)",
            "source": "data/generator.py",
            "unit": "unit",
            "budget": acak_budget,
            "description": "15 item acak deterministik dengan rasio anggaran 50% dari total biaya.",
            "items": [_enrich_item(it) for it in acak_items],
        },
    ]

    for idx, (judul, items, budget, penjelasan) in enumerate(greedy_failure.CONTOH_KASUS, start=1):
        scenarios.append({
            "id": f"greedy-gagal-{idx}",
            "name": f"Kasus Greedy Gagal #{idx}",
            "source": "algorithms/greedy_failure.py",
            "unit": "unit",
            "budget": budget,
            "description": f"{judul}. {penjelasan}",
            "items": [_enrich_item(it) for it in items],
        })
    return scenarios


def solve_comparison(
    raw_items: list,
    budget: int,
    selected_keys: list[str] | None = None,
    bf_max_n: int = main.BATAS_BRUTE_FORCE,
    node_limit: int = main.BATAS_NODE,
    dp_max_cells: int = dp.MAX_CELLS_DEFAULT,
) -> dict:
    """Menjalankan algoritma terpilih pada data yang sama dan mengembalikan ringkasan lengkap."""
    items = _normalize_items(raw_items)
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError("Anggaran harus berupa bilangan bulat minimal 0.")

    keys = selected_keys if selected_keys is not None else [m["key"] for m in ALGO_META]
    if not keys:
        raise ValueError("Pilih minimal satu algoritma untuk dijalankan.")

    results = []
    for key in keys:
        meta = ALGO_BY_KEY.get(key)
        if not meta:
            continue
        mod = meta["module"]
        nama = meta["name"]

        if key == "brute_force" and len(items) > bf_max_n:
            results.append({"key": key, "nama": nama, "dilewati": f"n = {len(items)} melebihi batas n <= {bf_max_n}"})
            continue

        start = time.perf_counter()
        try:
            if key in ("backtracking", "branch_and_bound"):
                selected, value, cost, nodes = mod.solve(items, budget, max_nodes=node_limit)
            elif key == "dp":
                selected, value, cost, nodes = mod.solve(items, budget, max_cells=dp_max_cells)
            elif key == "brute_force":
                selected, value, cost, nodes = mod.solve(items, budget, max_n=bf_max_n)
            else:
                selected, value, cost, nodes = mod.solve(items, budget)
        except NodeLimitExceeded:
            results.append({
                "key": key,
                "nama": nama,
                "dilewati": f"Melewati batas {node_limit:,} node".replace(",", "."),
            })
            continue
        except (ValueError, MemoryError) as exc:
            results.append({"key": key, "nama": nama, "dilewati": str(exc)})
            continue

        elapsed_s = time.perf_counter() - start
        results.append({
            "key": key,
            "nama": nama,
            "value": value,
            "cost": cost,
            "nodes": nodes,
            "detik": elapsed_s,
            "ms": round(elapsed_s * 1000, 3),
            "selected": [_enrich_item(it) for it in selected],
            "selected_names": [it["name"] for it in selected],
            "complexity": meta["complexity"],
        })

    optimal_value = main.nilai_optimal(results)
    finished = [r for r in results if "value" in r]
    for r in results:
        if "dilewati" in r:
            r["status"] = f"Dilewati: {r['dilewati']}"
            r["status_kind"] = "skipped"
        elif optimal_value is None:
            r["status"] = "Tanpa acuan optimal"
            r["status_kind"] = "unknown"
        elif r["value"] == optimal_value:
            r["status"] = "Optimal"
            r["status_kind"] = "optimal"
        else:
            gap = optimal_value - r["value"]
            r["status"] = f"Suboptimal (-{gap})"
            r["status_kind"] = "suboptimal"

    best = (
        max(finished, key=lambda h: (h["value"], -h["cost"], h["nama"] != "Greedy"))
        if finished
        else None
    )

    return {
        "budget": budget,
        "item_count": len(items),
        "total_all_cost": sum(it["cost"] for it in items),
        "total_all_value": sum(it["value"] for it in items),
        "optimal_value": optimal_value,
        "best": best,
        "results": results,
    }


def get_dp_table_preview(raw_items: list, budget: int, max_cells_ui: int = 3500) -> dict:
    """Menyusun tabel DP 0/1 Knapsack dan jalur traceback untuk divisualisasikan di antarmuka."""
    items = _normalize_items(raw_items)
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError("Anggaran harus berupa bilangan bulat minimal 0.")

    n = len(items)
    if n == 0:
        return {"empty": True, "reason": "Tambahkan minimal satu item untuk membangun tabel DP."}

    scale = 1
    scaled_items = items
    scaled_budget = budget
    raw_cells = (n + 1) * (budget + 1)

    if raw_cells > max_cells_ui:
        # Coba skalakan dengan FPB (GCD) bila semua biaya dan anggaran habis dibagi FPB > 1.
        all_costs = [it["cost"] for it in items if it["cost"] > 0]
        if budget > 0:
            all_costs.append(budget)
        g = math.gcd(*all_costs) if all_costs else 1
        if g > 1 and (n + 1) * ((budget // g) + 1) <= max_cells_ui:
            scale = g
            scaled_items = [{"name": it["name"], "cost": it["cost"] // g, "value": it["value"]} for it in items]
            scaled_budget = budget // g
        else:
            return {
                "too_large": True,
                "raw_cells": raw_cells,
                "max_cells_ui": max_cells_ui,
                "message": (
                    f"Tabel DP penuh berukuran {n + 1} x {budget + 1} ({raw_cells:,} sel) "
                    f"terlalu besar untuk dirender interaktif di browser (batas {max_cells_ui:,} sel). "
                    "Gunakan skenario Contoh Kecil, Kasus Greedy Gagal, atau perkecil satuan anggaran."
                ).replace(",", "."),
            }

    table = dp.build_table(scaled_items, scaled_budget)
    last = table[n]
    best_value = max(last)
    best_cost_scaled = last.index(best_value)

    traceback_cells = [[n, best_cost_scaled]]
    chosen_indices = []
    c = best_cost_scaled
    for i in range(n, 0, -1):
        if table[i][c] != table[i - 1][c]:
            chosen_indices.append(i - 1)
            c -= scaled_items[i - 1]["cost"]
        traceback_cells.append([i - 1, c])
    chosen_indices.reverse()

    # Untuk tabel yang lebar, tampilkan kolom yang memiliki nilai unik atau kelipatan penting bila > 28 kolom.
    total_cols = scaled_budget + 1
    if total_cols <= 28:
        col_indices = list(range(total_cols))
        cols_compressed = False
    else:
        important = {0, scaled_budget, best_cost_scaled}
        for _, col in traceback_cells:
            important.add(col)
        for col in range(total_cols):
            if last[col] != dp.UNREACHABLE and (col == 0 or last[col] != last[col - 1]):
                important.add(col)
        col_indices = sorted(important)[:40]
        cols_compressed = True

    return {
        "empty": False,
        "too_large": False,
        "scale": scale,
        "cols_compressed": cols_compressed,
        "col_indices": col_indices,
        "row_labels": ["Awal (0 item)"] + [f"{i}. {it['name']} (c={it['cost']}, v={it['value']})" for i, it in enumerate(items, start=1)],
        "table_subset": [[row[col] for col in col_indices] for row in table],
        "traceback_cells": traceback_cells,
        "chosen_indices": chosen_indices,
        "best_value": best_value,
        "best_cost": best_cost_scaled * scale,
        "total_cells": (n + 1) * (budget + 1),
    }


def get_greedy_failure_data() -> dict:
    """Mengembalikan 3 kasus klasik ketika Greedy gagal beserta hasil perbandingannya."""
    hasil = greedy_failure.jalankan_contoh()
    enriched = []
    for idx, item in enumerate(hasil):
        judul, items, budget, penjelasan = greedy_failure.CONTOH_KASUS[idx]
        enriched.append({
            **item,
            "scenario_id": f"greedy-gagal-{idx + 1}",
            "items": [_enrich_item(it) for it in items],
            "gap": item["optimal_value"] - item["greedy_value"],
        })
    return {"cases": enriched}


def run_greedy_stats(n: int = 12, trials: int = 100, seed: int = 42, ratio: float = 0.5) -> dict:
    if not (1 <= n <= 40):
        raise ValueError("Jumlah item (n) harus antara 1 dan 40.")
    if not (1 <= trials <= 500):
        raise ValueError("Jumlah percobaan (trials) harus antara 1 dan 500.")
    if not (0 < ratio <= 1):
        raise ValueError("Rasio anggaran harus lebih besar dari 0 dan maksimal 1.")
    res = greedy_failure.statistik_greedy(n=n, trials=trials, seed=seed, ratio=ratio)
    return {
        "n": res["n"],
        "trials": res["trials"],
        "persen_optimal": round(res["persen_optimal"], 2),
        "rata_rata_rasio_persen": round(res["rata_rata_rasio"] * 100, 2),
        "rasio_terburuk_persen": round(res["rasio_terburuk"] * 100, 2),
    }


def generate_random_scenario(
    n: int,
    seed: int,
    ratio: float,
    cost_min: int = 1,
    cost_max: int = 100,
    val_min: int = 1,
    val_max: int = 200,
) -> dict:
    items, budget = generate_instance(
        n=int(n),
        seed=int(seed),
        ratio=float(ratio),
        cost_range=(int(cost_min), int(cost_max)),
        value_range=(int(val_min), int(val_max)),
    )
    return {
        "items": [_enrich_item(it) for it in items],
        "budget": budget,
    }


def parse_csv_text(csv_text: str) -> list[dict]:
    if not csv_text or not csv_text.strip():
        raise ValueError("File CSV kosong.")
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as tmp:
        tmp.write(csv_text)
        tmp_path = tmp.name
    try:
        items = read_items(tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
    return [_enrich_item(it) for it in items]


def export_csv_text(raw_items: list) -> str:
    items = _normalize_items(raw_items)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(CSV_COLUMNS))
    writer.writeheader()
    for it in items:
        writer.writerow({k: it[k] for k in CSV_COLUMNS})
    return buf.getvalue()


def _read_csv_dict(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_benchmark_results() -> dict:
    """Memuat 5 CSV dan 5 gambar PNG hasil benchmark dari folder benchmark/hasil/."""
    tables = {
        "ringkasan": _read_csv_dict(os.path.join(BENCH_DIR, "ringkasan.csv")),
        "perbandingan_nilai": _read_csv_dict(os.path.join(BENCH_DIR, "perbandingan_nilai.csv")),
        "batas_brute_force": _read_csv_dict(os.path.join(BENCH_DIR, "batas_brute_force.csv")),
        "pemangkasan_bt_vs_bnb": _read_csv_dict(os.path.join(BENCH_DIR, "pemangkasan_bt_vs_bnb.csv")),
        "hasil_mentah": _read_csv_dict(os.path.join(BENCH_DIR, "hasil_mentah.csv")),
    }
    images = []
    for fname, title in PNG_INFO:
        full_path = os.path.join(BENCH_DIR, fname)
        if os.path.exists(full_path):
            with Image.open(full_path) as img:
                w, h = img.size
            images.append({
                "filename": fname,
                "url": f"/benchmark/hasil/{fname}?v={int(os.path.getmtime(full_path))}",
                "title": title,
                "width": w,
                "height": h,
            })
    return {"tables": tables, "images": images}


def run_live_benchmark(
    sizes: list[int],
    repeats: int = 2,
    ratio: float = 0.5,
    seed: int = 2024,
    node_limit: int = 500_000,
    bf_max_n: int = 16,
    batas_detik: float = 0.5,
    plot: bool = True,
) -> dict:
    """Menjalankan eksperimen benchmark langsung melalui benchmark/runner.py."""
    if not sizes or any(n < 1 or n > 120 for n in sizes):
        raise ValueError("Ukuran n harus antara 1 dan 120.")
    if not (1 <= repeats <= 10):
        raise ValueError("Jumlah ulangan (repeats) harus antara 1 dan 10.")
    if not (0 < ratio <= 1):
        raise ValueError("Rasio anggaran harus di antara 0 dan 1.")

    logs = []
    ukuran_pangkas = [n for n in sizes if n <= 20] or [8, 10, 12]
    res = bench_runner.jalankan_semua(
        out=BENCH_DIR,
        ukuran=sorted(sizes),
        repeats=int(repeats),
        ratio=float(ratio),
        seed=int(seed),
        node_limit=int(node_limit),
        bf_max_n=int(bf_max_n),
        batas_detik=float(batas_detik),
        ukuran_pemangkasan=ukuran_pangkas,
        plot=bool(plot),
        log=logs.append,
    )
    loaded = load_benchmark_results()
    return {
        "logs": logs,
        "batas_n": res["batas_n"],
        "benchmark": loaded,
    }


def list_docs() -> list[dict]:
    return [
        {"slug": d["slug"], "title": d["title"], "exists": os.path.exists(d["path"])}
        for d in DOC_FILES
    ]


def read_doc(slug: str) -> dict:
    doc = next((d for d in DOC_FILES if d["slug"] == slug), None)
    if not doc or not os.path.exists(doc["path"]):
        raise ValueError(f"Dokumen '{slug}' tidak ditemukan.")
    with open(doc["path"], encoding="utf-8") as fh:
        content = fh.read()
    return {"slug": doc["slug"], "title": doc["title"], "content": content}

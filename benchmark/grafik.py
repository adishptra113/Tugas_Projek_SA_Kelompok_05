"""Grafik hasil benchmark (PNG). Membutuhkan matplotlib (pip install matplotlib)."""
import os

import matplotlib

matplotlib.use("Agg")          # tanpa jendela, aman di server / CI
import matplotlib.pyplot as plt  # noqa: E402

GAYA = {
    "Brute Force": ("tab:red", "o"),
    "Greedy": ("tab:green", "s"),
    "DP 0/1 Knapsack": ("tab:blue", "^"),
    "Backtracking": ("tab:orange", "D"),
    "Branch and Bound": ("tab:purple", "v"),
}


def _seri(ringkasan, kolom):
    """{algoritma: ([n_ok], [nilai_ok], [n_dnf], [nilai_dnf])}. DNF memakai waktu sampai dihentikan."""
    out = {}
    for r in ringkasan:
        s = out.setdefault(r["algoritma"], ([], [], [], []))
        if r["status"] == "OK" and r[kolom] is not None:
            s[0].append(r["n"]); s[1].append(r[kolom])
        elif r["status"].startswith("DNF") and r.get("waktu_dnf_rata2_s") is not None and kolom == "waktu_rata2_s":
            s[2].append(r["n"]); s[3].append(r["waktu_dnf_rata2_s"])
    return out


def _garis(ringkasan, kolom, judul, ylabel, path, catatan_dnf=True):
    seri = _seri(ringkasan, kolom)
    fig, ax = plt.subplots(figsize=(8, 5))
    for nama, (xs, ys, xd, yd) in seri.items():
        warna, marker = GAYA.get(nama, (None, "o"))
        if xs:
            ax.plot(xs, ys, marker=marker, color=warna, label=nama)
        if xd:
            ax.scatter(xd, yd, marker="x", s=80, color=warna)
    ax.set_yscale("log")
    ax.set_xlabel("Jumlah item (n)")
    ax.set_ylabel(ylabel)
    ax.set_title(judul)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, frameon=False)
    if catatan_dnf and any(xd for _, _, xd, _ in seri.values()):
        ax.text(0.01, 0.015, "x = tidak selesai (melewati batas node); waktu = batas bawah",
                transform=ax.transAxes, fontsize=8, color="gray")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def grafik_waktu(ringkasan, path):
    return _garis(ringkasan, "waktu_rata2_s", "Waktu eksekusi vs n (skala log)", "Waktu rata-rata (detik)", path)


def grafik_memori(ringkasan, path):
    ring = [dict(r) for r in ringkasan]
    return _garis(ring, "memori_rata2_kib", "Puncak memori vs n (tracemalloc, skala log)",
                  "Memori puncak (KiB)", path, catatan_dnf=False)


def grafik_node(ringkasan, path):
    return _garis(ringkasan, "nodes_rata2", "Node / langkah yang dikunjungi vs n (skala log)",
                  "nodes_visited rata-rata", path, catatan_dnf=False)


def grafik_batas_bf(baris, path, batas_detik):
    fig, ax = plt.subplots(figsize=(8, 5))
    ukur = [b for b in baris if b["jenis"] == "terukur"]
    kira = [b for b in baris if b["jenis"] == "perkiraan"]
    ax.plot([b["n"] for b in ukur], [b["waktu_s"] for b in ukur], "o-", color="tab:red", label="terukur")
    if kira and ukur:
        xs = [ukur[-1]["n"]] + [b["n"] for b in kira]
        ys = [ukur[-1]["waktu_s"]] + [b["waktu_s"] for b in kira]
        ax.plot(xs, ys, "o--", color="gray", label="perkiraan (x2 tiap n+1)")
    ax.axhline(batas_detik, color="black", linestyle=":", label=f"batas praktis {batas_detik:g} detik")
    ax.set_yscale("log")
    ax.set_xlabel("Jumlah item (n)")
    ax.set_ylabel("Waktu Brute Force (detik)")
    ax.set_title("Batas praktis Brute Force")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def grafik_pemangkasan(baris, path):
    fig, ax = plt.subplots(figsize=(8, 5))
    xs = [b["n"] for b in baris]
    ax.plot(xs, [b["node_pohon_penuh"] for b in baris], "k:", label="pohon penuh 2^(n+1)-1")
    ax.plot(xs, [b["node_backtracking"] for b in baris], "D-", color="tab:orange", label="Backtracking")
    ax.plot(xs, [b["node_bnb"] for b in baris], "v-", color="tab:purple", label="Branch and Bound")
    ax.set_yscale("log")
    ax.set_xlabel("Jumlah item (n)")
    ax.set_ylabel("Node dikunjungi (rata-rata)")
    ax.set_title("Efektivitas pemangkasan: Backtracking vs Branch and Bound")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def buat_semua(ringkasan, batas_rows, pangkas_rows, out, batas_detik=1.0):
    os.makedirs(out, exist_ok=True)
    return [
        grafik_waktu(ringkasan, os.path.join(out, "grafik_waktu_vs_n.png")),
        grafik_memori(ringkasan, os.path.join(out, "grafik_memori_vs_n.png")),
        grafik_node(ringkasan, os.path.join(out, "grafik_node_vs_n.png")),
        grafik_batas_bf(batas_rows, os.path.join(out, "grafik_batas_brute_force.png"), batas_detik),
        grafik_pemangkasan(pangkas_rows, os.path.join(out, "grafik_pemangkasan_bt_vs_bnb.png")),
    ]

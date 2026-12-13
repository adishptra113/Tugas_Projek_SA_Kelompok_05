"""Antarmuka web Perencana Anggaran Knapsack. Jalankan: streamlit run ui/app.py"""
import os
import sys
import tempfile

import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import main  # noqa: E402
from data.csv_io import read_items  # noqa: E402
from data.generator import generate_instance  # noqa: E402

KAMPUS = "Studi kasus kegiatan kampus"
CONTOH = "Contoh kecil"
ACAK = "Data acak"
UNGGAH = "Unggah CSV"
FILE_BAWAAN = {
    KAMPUS: ("studi_kasus_kegiatan_kampus.csv", 15000),
    CONTOH: ("sample_items.csv", 5),
}
KOLOM = ["name", "cost", "value"]

st.set_page_config(page_title="Perencana Anggaran Knapsack", layout="centered")

# Streamlit tidak menyediakan opsi tema untuk target sentuh, fokus, dan reduced motion.
st.html("""<style>
button, [role="radio"], label:has(input) { cursor: pointer; }
button:disabled { cursor: not-allowed; }
.stButton button, .stDownloadButton button, [data-testid="stNumberInput"] button,
[data-testid="stRadio"] label, [data-testid="stCheckbox"] label { min-height: 44px; min-width: 44px; }
:focus-visible { outline: 3px solid #0F7B6C !important; outline-offset: 2px; }
@media (max-width: 640px) { h1 { font-size: 1.75rem !important; } h2 { font-size: 1.35rem !important; } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>""")


def muat_data(sumber):
    """Mengembalikan (items, anggaran_awal, kunci_tabel) atau None bila belum ada data."""
    if sumber in FILE_BAWAAN:
        nama, anggaran = FILE_BAWAAN[sumber]
        return read_items(os.path.join(ROOT, "data", nama)), anggaran, sumber
    if sumber == ACAK:
        kiri, kanan = st.columns(2)
        n = kiri.number_input("Jumlah item", 1, 100, 15)
        seed = kanan.number_input("Seed", 0, 10**9, 42)
        items, anggaran = generate_instance(int(n), seed=int(seed))
        return items, anggaran, f"acak-{n}-{seed}"
    berkas = st.file_uploader("File CSV dengan kolom name, cost, value", type="csv")
    if berkas is None:
        st.info("Belum ada data. Unggah file CSV untuk mulai.")
        return None
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "data.csv")
        with open(path, "wb") as f:
            f.write(berkas.getvalue())
        try:
            items = read_items(path)
        except (ValueError, UnicodeDecodeError) as e:
            st.error(f"CSV tidak bisa dibaca: {e}. Perbaiki file lalu unggah ulang.")
            return None
    anggaran = sum(it["cost"] for it in items) // 2
    return items, anggaran, f"csv-{berkas.file_id}"


def ke_items(df):
    """Mengubah isi tabel menjadi list item; melempar ValueError bila ada sel yang salah."""
    items = []
    for nomor, baris in enumerate(df.to_dict("records"), start=1):
        if all(pd.isna(baris[k]) or baris[k] == "" for k in KOLOM):
            continue
        if any(pd.isna(baris[k]) or baris[k] == "" for k in KOLOM):
            raise ValueError(f"Baris {nomor}: nama, biaya, dan nilai harus diisi.")
        biaya, nilai = float(baris["cost"]), float(baris["value"])
        if biaya < 0 or nilai < 0 or not biaya.is_integer() or not nilai.is_integer():
            raise ValueError(f"Baris {nomor}: biaya dan nilai harus bilangan bulat, minimal 0.")
        items.append({"name": str(baris["name"]), "cost": int(biaya), "value": int(nilai)})
    return items


def tampilkan_hasil(hasil, anggaran):
    optimal = main.nilai_optimal(hasil)
    selesai = [h for h in hasil if "value" in h]
    if not selesai:
        st.error("Tidak ada algoritma yang selesai. Kurangi jumlah item, perkecil satuan "
                 "anggaran, atau pilih algoritma lain.")
    else:
        terbaik = max(selesai, key=lambda h: (h["value"], -h["cost"], h["nama"] != "Greedy"))
        st.header("Rencana yang disarankan")
        if optimal is None:
            st.warning("Hanya Greedy yang selesai, jadi hasil ini belum tentu optimal.")
        st.write(f"Total nilai **{terbaik['value']}**, total biaya **{terbaik['cost']}** "
                 f"dari anggaran {anggaran} (hasil {terbaik['nama']}).")
        if terbaik["selected"]:
            pilihan = pd.DataFrame(terbaik["selected"])[KOLOM]
            st.dataframe(pilihan.rename(columns={"name": "Nama", "cost": "Biaya", "value": "Nilai"}),
                         hide_index=True, width="stretch")
            st.download_button("Unduh rencana (CSV)", pilihan.to_csv(index=False),
                               "rencana_anggaran.csv", "text/csv", on_click="ignore")
        else:
            st.info("Tidak ada item yang dipilih. Semua item melebihi anggaran atau bernilai 0.")

    st.header("Perbandingan algoritma")
    baris = []
    for h in hasil:
        if "dilewati" in h:
            baris.append({"Algoritma": h["nama"], "Status": f"Dilewati: {h['dilewati']}"})
            continue
        if optimal is None:
            status = "Tanpa acuan optimal"
        elif h["value"] == optimal:
            status = "Optimal"
        else:
            status = f"Kurang {optimal - h['value']} dari optimal"
        baris.append({"Algoritma": h["nama"], "Status": status, "Nilai": h["value"],
                      "Biaya": h["cost"], "Node/sel": h["nodes"],
                      "Waktu (ms)": round(h["detik"] * 1000, 3)})
    st.dataframe(pd.DataFrame(baris), hide_index=True, width="stretch")
    st.write("Arti node/sel berbeda per algoritma, jadi bandingkan pertumbuhannya. "
               "Geser tabel ke samping bila kolom terpotong.")
    for h in selesai:
        with st.expander(f"Item pilihan {h['nama']}"):
            st.write(", ".join(i["name"] for i in h["selected"]) or "Tidak ada item.")


st.title("Perencana Anggaran Knapsack")
st.write("Pilih kegiatan atau barang bernilai terbesar tanpa melewati anggaran.")

st.header("1. Data")
sumber = st.radio("Sumber data", [KAMPUS, CONTOH, ACAK, UNGGAH])
data = muat_data(sumber)

if data:
    items_awal, anggaran_awal, kunci = data
    st.write("Sel bisa diubah. Tambah baris di bagian bawah tabel.")
    df = st.data_editor(
        pd.DataFrame(items_awal, columns=KOLOM), num_rows="dynamic", hide_index=True,
        width="stretch", key=f"tabel-{kunci}",
        column_config={
            "name": st.column_config.TextColumn("Nama"),
            "cost": st.column_config.NumberColumn("Biaya", min_value=0, step=1),
            "value": st.column_config.NumberColumn("Nilai", min_value=0, step=1),
        },
    )

    st.header("2. Anggaran dan algoritma")
    anggaran = int(st.number_input(
        "Anggaran (satuan sama dengan kolom Biaya)", min_value=0, value=anggaran_awal,
        step=1, key=f"anggaran-{kunci}"))
    st.write("Algoritma yang dijalankan")
    algoritma = [(nama, modul) for nama, modul in main.muat_algoritma()
                 if st.checkbox(nama, value=True)]

    if not algoritma:
        st.info("Centang minimal satu algoritma untuk menghitung.")
    if st.button("Hitung rencana", type="primary", disabled=not algoritma, width="stretch"):
        try:
            items = ke_items(df)
            if not items:
                st.info("Tabel masih kosong. Tambahkan minimal satu item.")
            else:
                with st.spinner("Menghitung dengan algoritma terpilih..."):
                    hasil = main.bandingkan(items, anggaran, algoritma)
                tampilkan_hasil(hasil, anggaran)
        except ValueError as e:
            st.error(str(e))

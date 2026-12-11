"""Membaca dan menulis daftar item dari/ke file CSV dengan header: name,cost,value."""
import csv

REQUIRED = ("name", "cost", "value")


def read_items(path):
    items = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("File CSV kosong")
        header = [h.strip().lower() for h in reader.fieldnames]
        missing = [c for c in REQUIRED if c not in header]
        if missing:
            raise ValueError(f"Kolom CSV hilang: {', '.join(missing)}")
        for line_no, row in enumerate(reader, start=2):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            if not any(row.values()):
                continue  # lewati baris kosong
            if not row["name"]:
                raise ValueError(f"Baris {line_no}: name kosong")
            try:
                cost, value = int(row["cost"]), int(row["value"])
            except ValueError:
                raise ValueError(f"Baris {line_no}: cost/value harus bilangan bulat")
            if cost < 0 or value < 0:
                raise ValueError(f"Baris {line_no}: cost/value tidak boleh negatif")
            items.append({"name": row["name"], "cost": cost, "value": value})
    return items


def write_items(path, items):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(REQUIRED))
        w.writeheader()
        for it in items:
            w.writerow({k: it[k] for k in REQUIRED})

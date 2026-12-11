"""Generator data acak untuk pengujian knapsack. Hasil dapat diulang dengan seed."""
import random


def generate_items(n, seed=None, cost_range=(1, 100), value_range=(1, 200)):
    """Membuat n item acak: [{"name": "Item 01", "cost": int, "value": int}, ...]."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n harus bilangan bulat >= 0")
    for rng_name, rng in (("cost_range", cost_range), ("value_range", value_range)):
        lo, hi = rng
        if lo < 0 or hi < lo:
            raise ValueError(f"{rng_name} tidak valid: {rng}")
    rnd = random.Random(seed)
    width = max(2, len(str(n)))
    return [
        {
            "name": f"Item {i:0{width}d}",
            "cost": rnd.randint(*cost_range),
            "value": rnd.randint(*value_range),
        }
        for i in range(1, n + 1)
    ]


def generate_budget(items, ratio=0.5):
    """Anggaran = ratio x total biaya semua item (0 < ratio <= 1), minimal 0."""
    if not (0 < ratio <= 1):
        raise ValueError("ratio harus di antara 0 (tidak termasuk) dan 1")
    return int(sum(it["cost"] for it in items) * ratio)


def generate_instance(n, seed=None, ratio=0.5, **kwargs):
    """Mengembalikan (items, budget) siap pakai."""
    items = generate_items(n, seed=seed, **kwargs)
    return items, generate_budget(items, ratio)

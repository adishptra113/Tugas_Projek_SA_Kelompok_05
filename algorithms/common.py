"""Validasi input bersama untuk Greedy dan DP (aturan sama dengan brute_force)."""


def validate_items(items):
    if not isinstance(items, (list, tuple)):
        raise TypeError("items harus berupa list of dict")
    for idx, it in enumerate(items):
        if not isinstance(it, dict):
            raise TypeError(f"item ke-{idx} bukan dict")
        for key in ("name", "cost", "value"):
            if key not in it:
                raise ValueError(f"item ke-{idx} tidak punya field '{key}'")
        for key in ("cost", "value"):
            v = it[key]
            if isinstance(v, bool) or not isinstance(v, int):
                raise TypeError(f"item ke-{idx}: '{key}' harus bilangan bulat (int)")
            if v < 0:
                raise ValueError(f"item ke-{idx}: '{key}' tidak boleh negatif")


def validate_budget(budget):
    if isinstance(budget, bool) or not isinstance(budget, int):
        raise TypeError("budget harus bilangan bulat (int)")
    if budget < 0:
        raise ValueError("budget tidak boleh negatif")

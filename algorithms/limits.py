"""Pembatas pencarian bersama untuk algoritma berbasis pohon keputusan.

Backtracking murni berkompleksitas O(2^n) pada kasus terburuk. Agar benchmark / main.py
tidak "menggantung" pada n besar, solve() dapat diberi parameter opsional ``max_nodes``.
Bila jumlah node yang dikunjungi melewati batas itu, NodeLimitExceeded dilempar.
Tanpa ``max_nodes`` (default None) algoritma berjalan sampai selesai.
"""
import sys


class NodeLimitExceeded(RuntimeError):
    """Pencarian dihentikan karena jumlah node melewati ``max_nodes``."""

    def __init__(self, max_nodes):
        super().__init__(f"jumlah node melewati batas {max_nodes}")
        self.max_nodes = max_nodes


def ensure_recursion_limit(depth):
    """Pastikan batas rekursi Python cukup untuk pohon keputusan sedalam ``depth``."""
    needed = depth + 100
    if sys.getrecursionlimit() < needed:
        sys.setrecursionlimit(needed)

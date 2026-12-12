"""Uji alur antarmuka tanpa browser."""
import os

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = os.path.join(os.path.dirname(__file__), "..", "ui", "app.py")


def buka():
    return AppTest.from_file(APP, default_timeout=30).run()


def teks(at):
    return " ".join(m.value for m in at.markdown)


def test_studi_kasus_menghasilkan_rencana():
    at = buka()
    at.button[0].click().run()
    assert not at.exception
    assert "Total nilai **405**" in teks(at)


@pytest.mark.parametrize("sumber", ["Contoh kecil", "Data acak"])
def test_sumber_data_lain(sumber):
    at = buka()
    at.radio[0].set_value(sumber).run()
    at.button[0].click().run()
    assert not at.exception and "Total nilai" in teks(at)


def test_unggah_tanpa_file_menampilkan_petunjuk():
    at = buka()
    at.radio[0].set_value("Unggah CSV").run()
    assert "Belum ada data" in at.info[0].value and not at.button


def test_tanpa_algoritma_tombol_nonaktif():
    at = buka()
    for cb in at.checkbox:
        cb.uncheck()
    at.run()
    assert at.button[0].disabled and at.info

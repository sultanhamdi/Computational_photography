import numpy as np
import pandas as pd
import pytest

from src.pipeline import METODE
from survei import acak_urutan, gambar_soal, hitung


def test_urutan_tetap_dan_memuat_semua_metode():
    kunci = acak_urutan(["a", "b", "c"], 42)
    assert kunci == acak_urutan(["a", "b", "c"], 42)
    assert all(sorted(k[h] for h in "ABCD") == sorted(METODE) for k in kunci)


def test_hitung_memetakan_huruf_ke_metode():
    kunci = pd.DataFrame(acak_urutan(["a", "b"], 1))
    suara = pd.DataFrame({"responden": ["R1", "R2", "R3"], "soal_1": ["A", "a ", None], "soal_2": ["B", "C", None]})
    df, n = hitung(suara, kunci)
    assert n == 2 and df["total"].sum() == 4
    assert df.loc[kunci["A"][0], "a"] == 2
    assert df.loc[kunci["B"][1], "b"] == 1


def test_jawaban_tidak_sah_ditolak():
    kunci = pd.DataFrame(acak_urutan(["a", "b"], 1))
    with pytest.raises(ValueError):
        hitung(pd.DataFrame({"responden": ["R1"], "soal_1": ["E"], "soal_2": ["A"]}), kunci)
    with pytest.raises(ValueError):
        hitung(pd.DataFrame({"responden": ["R1"], "soal_1": ["A"], "soal_2": [None]}), kunci)


def test_gambar_soal_menyusun_dua_kali_dua():
    img = gambar_soal([np.full((40, 100, 3), v) for v in (0.1, 0.2, 0.3, 0.4)])
    assert img.shape == (2 * (70 + 40 + 10), 2 * 120, 3)
    assert img[90, 60, 0] == 0.1 and img[90, 180, 0] == 0.2 and img[210, 60, 0] == 0.3

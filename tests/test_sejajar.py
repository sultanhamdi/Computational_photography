"""Uji penyejajaran foto acuan: citra digeser dan digelapkan, lalu harus kembali cocok."""
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.sejajar import kotak_valid, sejajarkan


@pytest.fixture
def latar():
    rng = np.random.default_rng(0)
    kecil = rng.random((60, 50, 3))
    return cv2.GaussianBlur(cv2.resize(kecil, (500, 600), interpolation=cv2.INTER_NEAREST), (0, 0), 1)


def test_geser_dan_gelap_terkoreksi(latar):
    M = np.float32([[1, 0, 35], [0, 1, -25]])
    acuan = cv2.warpAffine(latar, M, (500, 600)) * 0.7
    hasil, (x, y, w, h) = sejajarkan(acuan, latar)
    assert w * h > 0.75 * 500 * 600
    assert np.abs(acuan - latar).mean() > 0.1
    assert np.abs(hasil - latar)[y:y + h, x:x + w].mean() < 0.03


def test_tanpa_tekstur_ditolak():
    polos = np.full((300, 300, 3), 0.5)
    with pytest.raises(ValueError, match="sejajar"):
        sejajarkan(polos, polos)


def test_kotak_valid_tidak_memuat_piksel_kosong():
    valid = np.ones((100, 120), bool)
    valid[:15] = False
    valid[:, -20:] = False
    x, y, w, h = kotak_valid(valid)
    assert valid[y:y + h, x:x + w].all()
    assert w * h == 85 * 100

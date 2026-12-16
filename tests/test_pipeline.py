"""Uji dengan citra sintetis yang jawabannya diketahui. Jalankan: python -m pytest"""
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pytest
import yaml
from PIL import Image

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
import demo
import run_all
from src.blending import alpha_blend, feathering, kotak_objek, poisson_blend, tempatkan
from src.citra import simpan
from src.harmonization import harmonize, statistik_lab
from src.matting import closed_form, rapikan_trimap, trimap_dari_mask
from src.metrik import sad_mse
from src.pipeline import jalankan


def tekstur(h, w, warna, seed, amplitudo=0.08):
    rng = np.random.default_rng(seed)
    n = cv2.GaussianBlur(rng.standard_normal((h, w)), (0, 0), 6)
    return np.clip(np.array(warna) + amplitudo * (n / n.std())[..., None], 0, 1)


@pytest.fixture
def adegan():
    """Lingkaran bertepi lembut dengan alpha sejati yang diketahui."""
    h, w = 300, 360
    y, x = np.mgrid[:h, :w]
    alpha = np.clip((90 - np.hypot(x - 180, y - 150)) / 12 + 0.5, 0, 1)
    F, B = tekstur(h, w, (0.8, 0.3, 0.2), 1), tekstur(h, w, (0.2, 0.4, 0.7), 2)
    return alpha_blend(F, B, alpha), alpha, F


def test_trimap_lebar_dan_nilai():
    mask = np.zeros((100, 100))
    mask[:, 50:] = 1
    t = trimap_dari_mask(mask, 10)
    assert (t[50] == 0.5).sum() == 20
    assert t[50, 10] == 0 and t[50, 90] == 1
    assert list(rapikan_trimap(np.array([0, 128 / 255, 1.0]))) == [0, 0.5, 1]


def test_closed_form_mendekati_alpha_sejati(adegan):
    img, alpha, _ = adegan
    trimap = trimap_dari_mask(alpha, 15)
    hasil, _ = closed_form(img, trimap)
    unknown = trimap == 0.5
    _, mse = sad_mse(hasil, alpha, unknown)
    _, mse_biner = sad_mse((alpha > 0.5).astype(float), alpha, unknown)
    assert mse < 0.005 and mse < mse_biner


def test_trimap_tanpa_objek_ditolak():
    with pytest.raises(ValueError, match="Trimap"):
        closed_form(np.zeros((50, 50, 3)), np.zeros((50, 50)))


def test_compositing_ekstrem():
    F, B = np.ones((4, 4, 3)), np.zeros((4, 4, 3))
    for a in (0, 0.25, 1):
        assert np.allclose(alpha_blend(F, B, np.full((4, 4), a)), a)


def test_feathering():
    a = np.zeros((60, 60))
    a[:, 30:] = 1
    assert feathering(a, 0) is a
    lebar = [((feathering(a, r)[30] > 0.01) & (feathering(a, r)[30] < 0.99)).sum() for r in (3, 9)]
    assert 0 < lebar[0] < lebar[1]


def test_penempatan(adegan):
    _, alpha, _ = adegan
    (k,) = tempatkan([alpha], alpha, (400, 500), tinggi=0.5, x=0.4, y=0.9)
    x0, y0, x1, y1 = kotak_objek(k)
    assert abs((y1 - y0) - 200) <= 3 and abs(y1 - 360) <= 3 and abs((x0 + x1) / 2 - 200) <= 3


@pytest.mark.parametrize("geser", [0, 90])  # 90: objek menempel tepi kanan kanvas
def test_poisson_tidak_menggeser_objek(adegan, geser):
    """Mengkloning citra ke dirinya sendiri harus menghasilkan citra yang sama."""
    img, alpha, _ = adegan
    hasil = poisson_blend(img, img, np.roll(alpha, geser, axis=1))
    assert np.abs(hasil - img).max() < 0.03


def test_poisson_objek_terpotong_tepi_foto(adegan):
    """Objek yang menyentuh tepi fotonya tidak boleh memunculkan garis gelap dari luar foto."""
    _, alpha, _ = adegan
    trimap = trimap_dari_mask(alpha, 15)[150:]  # objek terpotong di sisi atas
    polos = np.full((150, 360, 3), 0.5)
    polos[alpha[150:] > 0.5] = 0.6
    bg = np.full((300, 360, 3), 0.5)
    p = {"epsilon": 1e-7, "feather": 0, "poisson_dilate": 5, "strength": 0}
    hasil = jalankan(polos, trimap, bg, p, {"tinggi": 0.3, "x": 0.5, "y": 0.8})["komposit"]["Poisson"]
    assert hasil.min() > 0.4


def test_harmonization_menyamakan_statistik(adegan):
    _, alpha, F = adegan
    bg = tekstur(200, 200, (0.45, 0.5, 0.4), 3, 0.05)
    sf, sb = statistik_lab(F, alpha), statistik_lab(bg)
    mean, std = statistik_lab(harmonize(F, sf, sb), alpha)
    assert np.allclose(mean, sb[0], atol=0.5) and np.allclose(std, sb[1], atol=0.5)
    assert np.allclose(harmonize(F, sf, sb, strength=0), F, atol=2e-3)


@pytest.fixture
def berkas(adegan, tmp_path):
    img, alpha, F = adegan
    bg = tekstur(300, 360, (0.5, 0.6, 0.4), 4)
    simpan(tmp_path / "fg.png", img)
    simpan(tmp_path / "bg.png", bg)
    simpan(tmp_path / "mask.png", (alpha > 0.5).astype(float))
    simpan(tmp_path / "trimap.png", trimap_dari_mask(alpha, 15))
    simpan(tmp_path / "acuan.png", alpha_blend(F, bg, alpha))
    simpan(tmp_path / "alpha.png", alpha[50:250, 20:220])
    return tmp_path


def test_run_all_menghasilkan_semua_tabel(berkas):
    cfg = yaml.safe_load((AKAR / "config.yaml").read_text(encoding="utf-8"))
    cfg["ablation_trimap_width"] = [5, 10, 20, 40]
    cfg["pasangan"] = [{
        "id": "uji", "fg": "fg.png", "bg": "bg.png", "trimap": "trimap.png", "acuan": "acuan.png",
        "posisi": {"tinggi": 0.62, "x": 0.5, "y": 0.81}, "zoom": [80, 60, 100, 100],
        "alpha_crop": [{"kotak": [20, 50, 200, 200], "alpha": "alpha.png"}]}]
    (berkas / "c.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")

    isi = []
    for nama in ("a", "b"):  # dua kali: hasil harus identik
        run_all.main(["--config", str(berkas / "c.yaml"), "--out", str(berkas / nama)])
        isi.append([(berkas / nama / "tabel" / f"{t}.csv").read_text()
                    for t in ("alpha", "ablation", "komposit", "lab")])
    assert isi[0] == isi[1]
    assert len(pd.read_csv(berkas / "a/tabel/ablation.csv")) == 4
    assert len(pd.read_csv(berkas / "a/tabel/komposit.csv")) == 8
    for g in ("uji_grid", "uji_zoom", "ablation"):
        assert (berkas / "a/gambar" / f"{g}.png").exists()


def test_run_all_acuan_bergeser_disejajarkan(berkas):
    """Acuan yang digeser dan digelapkan harus memberi skor yang hampir sama dengan acuan sempurna."""
    acuan = np.asarray(Image.open(berkas / "acuan.png"), float) / 255
    geser = cv2.warpAffine(acuan, np.float32([[1, 0, 12], [0, 1, -8]]), (360, 300), borderMode=cv2.BORDER_REFLECT)
    simpan(berkas / "acuan_geser.png", geser * 0.75 + 0.05)

    cfg = yaml.safe_load((AKAR / "config.yaml").read_text(encoding="utf-8"))
    dasar = {"id": "uji", "fg": "fg.png", "bg": "bg.png", "trimap": "trimap.png",
             "posisi": {"tinggi": 0.62, "x": 0.5, "y": 0.81}}
    psnr = {}
    for nama, tambahan in (("sempurna", {"acuan": "acuan.png"}),
                           ("geser", {"acuan": "acuan_geser.png", "sejajarkan": True})):
        cfg["pasangan"] = [{**dasar, **tambahan}]
        (berkas / "c.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
        run_all.main(["--config", str(berkas / "c.yaml"), "--out", str(berkas / nama)])
        df = pd.read_csv(berkas / nama / "tabel" / "komposit.csv")
        psnr[nama] = df[(df.metode == "Feathering") & (df.wilayah == "seluruh citra")].PSNR.item()
    assert psnr["geser"] > psnr["sempurna"] - 4


def test_demo_input_baru(berkas):
    demo.main(["--fg", str(berkas / "fg.png"), "--mask", str(berkas / "mask.png"), "--bg", str(berkas / "bg.png"),
               "--feather", "15", "--trimap-width", "20", "--out", str(berkas / "demo")])
    assert len(list((berkas / "demo").glob("*.png"))) == 5

"""Pipeline utama, dipakai bersama oleh run_all.py dan demo.py."""
import numpy as np

from .blending import alpha_blend, feathering, poisson_blend, tempatkan
from .harmonization import harmonize, statistik_lab
from .matting import closed_form

METODE = ["Feathering", "Feathering + harmonization", "Poisson", "Poisson + harmonization"]


def jalankan(fg, trimap, bg, p, posisi=None):
    """Satu objek + satu latar -> alpha, empat komposit, dan statistik Lab. p = dict parameter."""
    # 1. Matting pada foto objek
    alpha, F = closed_form(fg, trimap, p["epsilon"])

    # 2. Pindahkan foto asli, warna objek F, dan alpha ke koordinat latar
    asli_k, F_k, alpha_k, ada = tempatkan(
        [fg, F, alpha, np.ones(alpha.shape)], alpha, bg.shape, **(posisi or {}))

    # 3. Harmonization: transformasi dihitung dari objek saja (berbobot alpha)
    stat_fg, stat_bg = statistik_lab(F_k, alpha_k), statistik_lab(bg)
    F_h = harmonize(F_k, stat_fg, stat_bg, p["strength"])
    asli_h = harmonize(asli_k, stat_fg, stat_bg, p["strength"])

    # 4. Blending. Feathering memakai F, Poisson memakai foto asli beserta gradiennya
    alpha_f = feathering(alpha_k, p["feather"])
    komposit = [
        alpha_blend(F_k, bg, alpha_f),
        alpha_blend(F_h, bg, alpha_f),
        poisson_blend(asli_k, bg, alpha_k, p["poisson_dilate"], ada > 0.5),
        poisson_blend(asli_h, bg, alpha_k, p["poisson_dilate"], ada > 0.5),
    ]
    return {
        "alpha": alpha,
        "alpha_kanvas": alpha_k,
        "komposit": dict(zip(METODE, komposit)),
        "lab": {"fg_sebelum": stat_fg, "fg_sesudah": statistik_lab(F_h, alpha_k), "bg": stat_bg},
    }

"""Live demo pada citra dan mask baru.

Contoh: python demo.py --fg objek.jpg --mask mask.png --bg latar.jpg --feather 15 --trimap-width 20
"""
import argparse
import os
import sys
import time
from pathlib import Path

import yaml

from src import gambar
from src.citra import baca_abu, baca_rgb, simpan
from src.matting import rapikan_trimap, trimap_dari_mask
from src.pipeline import jalankan

AKAR = Path(__file__).resolve().parent


def main(argv=None):
    cfg = yaml.safe_load((AKAR / "config.yaml").read_text(encoding="utf-8"))
    p = cfg["parameter"]

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fg", required=True, help="foto objek")
    sumber = ap.add_mutually_exclusive_group(required=True)
    sumber.add_argument("--mask", help="mask biner, putih = objek; trimap dibuat otomatis")
    sumber.add_argument("--trimap", help="trimap siap pakai: hitam, abu, putih")
    ap.add_argument("--bg", help="latar; default: latar pasangan pertama di config.yaml")
    ap.add_argument("--trimap-width", type=int, default=p["trimap_width"])
    ap.add_argument("--epsilon", type=float, default=p["epsilon"])
    ap.add_argument("--feather", type=int, default=p["feather"])
    ap.add_argument("--poisson-dilate", type=int, default=p["poisson_dilate"])
    ap.add_argument("--strength", type=float, default=p["strength"])
    ap.add_argument("--tinggi", type=float, default=0.6, help="tinggi objek / tinggi latar")
    ap.add_argument("--x", type=float, default=0.5, help="posisi tengah objek, 0..1")
    ap.add_argument("--y", type=float, default=0.95, help="posisi dasar objek, 0..1")
    ap.add_argument("--out", type=Path, default=AKAR / "results" / "demo")
    ap.add_argument("--buka", action="store_true", help="buka grid setelah selesai (Windows)")
    a = ap.parse_args(argv)

    if a.bg is None:
        if not cfg.get("pasangan"):
            ap.error("--bg wajib diisi karena config.yaml belum punya pasangan foto")
        a.bg = AKAR / cfg["pasangan"][0]["bg"]

    mulai = time.perf_counter()
    fg, bg = baca_rgb(a.fg, cfg["max_side"]), baca_rgb(a.bg, cfg["max_side"])
    if a.mask:
        trimap = trimap_dari_mask(baca_abu(a.mask, fg.shape[:2]), a.trimap_width)
    else:
        trimap = rapikan_trimap(baca_abu(a.trimap, fg.shape[:2]))
    param = {"epsilon": a.epsilon, "feather": a.feather,
             "poisson_dilate": a.poisson_dilate, "strength": a.strength}
    r = jalankan(fg, trimap, bg, param, {"tinggi": a.tinggi, "x": a.x, "y": a.y})

    grid = a.out / "grid.png"
    gambar.grid(grid, {"Foto objek": fg, "Trimap": trimap, "Alpha": r["alpha"], "Latar": bg, **r["komposit"]})
    for metode, img in r["komposit"].items():
        simpan(a.out / (metode.lower().replace(" + ", "_") + ".png"), img)
    print(f"Selesai dalam {time.perf_counter() - mulai:.1f} detik: {grid}")
    if a.buka and sys.platform == "win32":
        os.startfile(grid)


if __name__ == "__main__":
    main()

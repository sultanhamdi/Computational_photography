"""Alat kuas untuk anotasi manual.

Trimap : python buat_trimap.py data/raw/foto.jpg data/anotasi/foto_trimap.png
Alpha  : python buat_trimap.py data/raw/foto.jpg data/anotasi/foto_alpha1.png --crop 400 150

Tombol trimap : 1 = latar, 2 = belum pasti, 3 = objek
Tombol alpha  : 0..9 = alpha 0 (latar) sampai 1 (objek)
Keduanya      : klik/seret = kuas, [ dan ] = ukuran kuas, f = isi wilayah di bawah kursor,
                v = ganti tampilan, z = undo, s = simpan, q = keluar (simpan dulu!)
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
import yaml

from src.citra import baca_abu, baca_rgb, ke_uint8, simpan

SISI_TAMPIL = 800  # sisi terpanjang jendela


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("foto")
    ap.add_argument("keluaran", type=Path)
    ap.add_argument("--crop", type=int, nargs=2, metavar=("X", "Y"), help="mode alpha pada crop 200x200")
    a = ap.parse_args()

    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    foto = baca_rgb(a.foto, cfg["max_side"])
    if a.crop:
        x, y = a.crop
        if not (0 <= x <= foto.shape[1] - 200 and 0 <= y <= foto.shape[0] - 200):
            ap.error(f"crop keluar dari foto; ukuran kerja foto {foto.shape[1]}x{foto.shape[0]}")
        foto = foto[y:y + 200, x:x + 200]
        nilai = {ord(str(k)): round(255 * k / 9) for k in range(10)}
    else:
        nilai = {ord("1"): 0, ord("2"): 128, ord("3"): 255}

    h, w = foto.shape[:2]
    # Lanjutkan anotasi lama bila ada; selain itu mulai dari kosong (semua latar)
    if a.keluaran.exists():
        peta = ke_uint8(baca_abu(a.keluaran, (h, w)))
    else:
        peta = np.zeros((h, w), np.uint8)
    skala = SISI_TAMPIL / max(h, w)
    ukuran = (round(w * skala), round(h * skala))
    dasar = cv2.resize(cv2.cvtColor(ke_uint8(foto), cv2.COLOR_RGB2BGR), ukuran, interpolation=cv2.INTER_CUBIC)
    s = {"warna": nilai[ord("2")], "kuas": 4 if a.crop else 15, "pos": (0, 0), "lama": None, "tampil": 0, "undo": []}

    def mouse(event, mx, my, flags, _):
        titik = (min(max(int(mx / skala), 0), w - 1), min(max(int(my / skala), 0), h - 1))
        if event == cv2.EVENT_LBUTTONDOWN:
            s["undo"] = s["undo"][-19:] + [peta.copy()]
            s["lama"] = titik
        if s["lama"] is not None:
            cv2.line(peta, s["lama"], titik, s["warna"], s["kuas"])
            s["lama"] = titik
        if event == cv2.EVENT_LBUTTONUP:
            s["lama"] = None
        s["pos"] = titik

    cv2.namedWindow("anotasi")
    cv2.setMouseCallback("anotasi", mouse)
    print(__doc__)
    while True:
        # Tampilan: 0 = foto + warna (biru latar, merah objek), 1 = foto saja, 2 = peta saja
        besar = cv2.resize(peta, ukuran, interpolation=cv2.INTER_NEAREST)
        if s["tampil"] == 0:
            layar = cv2.addWeighted(dasar, 0.6, cv2.applyColorMap(besar, cv2.COLORMAP_JET), 0.4, 0)
        elif s["tampil"] == 1:
            layar = dasar.copy()
        else:
            layar = cv2.cvtColor(besar, cv2.COLOR_GRAY2BGR)
        pusat = (round((s["pos"][0] + 0.5) * skala), round((s["pos"][1] + 0.5) * skala))
        cv2.circle(layar, pusat, max(1, round(s["kuas"] * skala / 2)), (255, 255, 255), 1)
        cv2.imshow("anotasi", layar)

        tombol = cv2.waitKey(15) & 0xFF
        if tombol in nilai:
            s["warna"] = nilai[tombol]
        elif tombol == ord("["):
            s["kuas"] = max(1, round(s["kuas"] * 0.8) - 1)
        elif tombol == ord("]"):
            s["kuas"] = min(200, round(s["kuas"] * 1.2) + 1)
        elif tombol == ord("v"):
            s["tampil"] = (s["tampil"] + 1) % 3
        elif tombol == ord("z") and s["undo"]:
            peta[:] = s["undo"].pop()
        elif tombol == ord("f"):
            s["undo"] = s["undo"][-19:] + [peta.copy()]
            cv2.floodFill(peta, None, s["pos"], s["warna"])
        elif tombol == ord("s"):
            simpan(a.keluaran, peta / 255.0)
            print("Tersimpan:", a.keluaran)
            if a.crop:
                print(f"Untuk config.yaml:  - {{kotak: [{x}, {y}, 200, 200], alpha: {a.keluaran.as_posix()}}}")
        elif tombol == ord("q") or cv2.getWindowProperty("anotasi", cv2.WND_PROP_VISIBLE) < 1:
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

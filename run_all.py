"""Reproduksi semua tabel dan gambar:  python run_all.py"""
import argparse
import random
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import yaml

from src import gambar
from src.blending import feathering, kotak_objek
from src.citra import baca_abu, baca_rgb, simpan
from src.matting import closed_form, rapikan_trimap, trimap_dari_mask
from src.metrik import psnr_ssim_lpips, sad_mse
from src.pipeline import jalankan
from src.sejajar import sejajarkan
from survei import tulis_hasil


def potong(img, kotak):
    x, y, w, h = kotak
    return img[y:y + h, x:x + w]


def irisan(kotak_xyxy, kotak_xywh):
    """Kotak objek (x0, y0, x1, y1) yang dipotong ke dalam area valid (x, y, w, h)."""
    x, y, w, h = kotak_xywh
    x0, y0 = max(kotak_xyxy[0], x), max(kotak_xyxy[1], y)
    x1, y1 = min(kotak_xyxy[2], x + w), min(kotak_xyxy[3], y + h)
    if x0 >= x1 or y0 >= y1:
        raise ValueError("Objek berada di luar area yang ada di kedua foto; periksa posisi di config.yaml.")
    return x0, y0, x1 - x0, y1 - y0


def baca_crop(pasangan, akar, trimap):
    """Anotasi alpha manual: daftar (nama, kotak, alpha acuan, piksel unknown)."""
    daftar = []
    for i, c in enumerate(pasangan.get("alpha_crop", []), 1):
        acuan = baca_abu(akar / c["alpha"])
        unknown = potong(trimap, c["kotak"]) == 0.5
        if acuan.shape != unknown.shape:
            raise ValueError(f"{c['alpha']}: ukuran {acuan.shape} tidak sama dengan kotak {unknown.shape}")
        daftar.append((f"{pasangan['id']} #{i}", c["kotak"], acuan, unknown))
    return daftar


def proses(pasangan, cfg, akar, out, tabel):
    nama, p, sisi = pasangan["id"], cfg["parameter"], cfg["max_side"]
    fg, bg = baca_rgb(akar / pasangan["fg"], sisi), baca_rgb(akar / pasangan["bg"], sisi)
    trimap = rapikan_trimap(baca_abu(akar / pasangan["trimap"], fg.shape[:2]))
    r = jalankan(fg, trimap, bg, p, pasangan.get("posisi"))

    # Statistik warna Lab objek vs. latar
    mean_bg, std_bg = r["lab"]["bg"]
    for tahap in ("sebelum", "sesudah"):
        mean, std = r["lab"][f"fg_{tahap}"]
        tabel["lab"].append({"pasangan": nama, "harmonization": tahap,
                             **{f"selisih_mean_{k}": v for k, v in zip("Lab", abs(mean - mean_bg))},
                             **{f"selisih_std_{k}": v for k, v in zip("Lab", abs(std - std_bg))}})

    # SAD dan MSE alpha, lalu ablation lebar trimap pada piksel evaluasi yang sama
    crops = baca_crop(pasangan, akar, trimap)
    for label, a in (("closed-form", r["alpha"]),
                     ("closed-form + feathering", feathering(r["alpha"], p["feather"]))):
        for crop, kotak, acuan, unknown in crops:
            sad, mse = sad_mse(potong(a, kotak), acuan, unknown)
            tabel["alpha"].append({"crop": crop, "alpha": label, "SAD": sad, "MSE": mse})
    if crops:
        for width in cfg["ablation_trimap_width"]:
            a, _ = closed_form(fg, trimap_dari_mask(r["alpha"], width), p["epsilon"])
            for crop, kotak, acuan, unknown in crops:
                sad, mse = sad_mse(potong(a, kotak), acuan, unknown)
                tabel["ablation"].append({"crop": crop, "trimap_width": width, "SAD": sad, "MSE": mse})

    # Komposit terhadap foto acuan: seluruh citra dan kotak objek
    panel_acuan = {}
    if pasangan.get("acuan"):
        acuan = baca_rgb(akar / pasangan["acuan"], sisi)
        seluruh = (0, 0, bg.shape[1], bg.shape[0])
        if pasangan.get("sejajarkan"):
            # Objek tidak dipakai untuk menyamakan exposure; posisi di config harus mirip posisi di acuan
            objek = cv2.dilate((r["alpha_kanvas"] > 0.05).astype(np.uint8), np.ones((51, 51), np.uint8)) > 0
            acuan, seluruh = sejajarkan(acuan, bg, abaikan=objek)
        elif acuan.shape != bg.shape:
            raise ValueError(f"{nama}: ukuran foto acuan {acuan.shape} berbeda dengan latar {bg.shape}. "
                             "Tambahkan 'sejajarkan: true' bila HP sempat bergeser.")
        panel_acuan = {"Acuan": acuan}
        for metode, img in r["komposit"].items():
            for wilayah, k in (("seluruh citra", seluruh),
                               ("kotak objek", irisan(kotak_objek(r["alpha_kanvas"]), seluruh))):
                tabel["komposit"].append({"pasangan": nama, "metode": metode, "wilayah": wilayah,
                                          **psnr_ssim_lpips(potong(img, k), potong(acuan, k))})

    # Gambar
    hasil = {**r["komposit"], **panel_acuan}
    gambar.grid(out / "gambar" / f"{nama}_grid.png",
                {"Foto objek": fg, "Trimap": trimap, "Alpha": r["alpha"], "Latar": bg, **hasil})
    if pasangan.get("zoom"):
        gambar.grid(out / "gambar" / f"{nama}_zoom.png",
                    {j: potong(img, pasangan["zoom"]) for j, img in hasil.items()}, kolom=len(hasil))
    if pasangan.get("zoom_alpha"):  # koordinat pada foto objek, untuk melihat tepi alpha dari dekat
        gambar.grid(out / "gambar" / f"{nama}_zoom_alpha.png",
                    {j: potong(img, pasangan["zoom_alpha"]) for j, img in
                     (("Foto objek", fg), ("Trimap", trimap), ("Alpha", r["alpha"]))}, kolom=3)
    for metode, img in r["komposit"].items():
        simpan(out / "komposit" / nama / (metode.lower().replace(" + ", "_") + ".png"), img)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=Path(__file__).parent / "config.yaml", type=Path)
    ap.add_argument("--out", default=Path(__file__).parent / "results", type=Path)
    args = ap.parse_args(argv)

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    if not cfg.get("pasangan"):
        sys.exit("Belum ada pasangan foto. Isi bagian 'pasangan' di config.yaml (contohnya ada di sana).")
    random.seed(cfg["seed"])
    np.random.seed(cfg["seed"])

    tabel = {"alpha": [], "ablation": [], "komposit": [], "lab": []}
    for pasangan in cfg["pasangan"]:
        print("Memproses", pasangan["id"], flush=True)
        proses(pasangan, cfg, args.config.resolve().parent, args.out, tabel)

    (args.out / "tabel").mkdir(parents=True, exist_ok=True)
    for nama, baris in tabel.items():
        if not baris:
            print(f"Tabel '{nama}' dilewati: anotasi atau foto acuannya belum ada di config.yaml")
            continue
        df = pd.DataFrame(baris)
        df.to_csv(args.out / "tabel" / f"{nama}.csv", index=False, float_format="%.4f")
        print(f"\n[{nama}]\n{df.round(4).to_string(index=False)}")
        if nama == "ablation":
            gambar.grafik_ablation(args.out / "gambar" / "ablation.png", df)
    tulis_hasil(Path(__file__).parent / "survei", args.out / "tabel")

    # Kolase data untuk slide 3: setiap foto bersebelahan dengan frame NRP-nya
    foto = sorted((args.config.resolve().parent / "data" / "raw").glob("*.jpg"))
    if foto:
        gambar.grid(args.out / "gambar" / "kolase_data.png", {f.stem: baca_rgb(f, 400) for f in foto}, kolom=6)
    print("\nSelesai. Hasil ada di", args.out)


if __name__ == "__main__":
    main()

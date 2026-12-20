"""Survei responden.

python survei.py            membuat gambar soal, kunci, dan lembar suara kosong di survei/
python survei.py --hitung   menghitung suara dari survei/suara.csv
"""
import argparse
import random
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import yaml

from src.citra import baca_rgb, simpan
from src.pipeline import METODE

AKAR = Path(__file__).parent
HURUF = "ABCD"


def acak_urutan(pasangan, seed):
    """Satu soal per pasangan. Letak metode di A-D diacak, tetapi selalu sama untuk seed yang sama."""
    acak = random.Random(seed)
    return [{"soal": f"soal_{i}", "pasangan": id, **dict(zip(HURUF, acak.sample(METODE, 4)))}
            for i, id in enumerate(pasangan, 1)]


def gambar_soal(citra):
    """Empat komposit dalam susunan 2x2. Judulnya hanya huruf, tanpa nama metode."""
    panel = []
    for huruf, img in zip(HURUF, citra):
        judul = np.full((70, img.shape[1], 3), 255, np.uint8)
        cv2.putText(judul, huruf, (img.shape[1] // 2 - 20, 55), cv2.FONT_HERSHEY_SIMPLEX, 1.8, (0, 0, 0), 4)
        panel.append(cv2.copyMakeBorder(np.vstack([judul / 255, img]), 0, 10, 10, 10, cv2.BORDER_CONSTANT, value=(1, 1, 1)))
    return np.vstack([np.hstack(panel[:2]), np.hstack(panel[2:])])


def hitung(suara, kunci):
    """Ubah huruf pilihan responden menjadi nama metode, lalu jumlahkan per pasangan dan total."""
    suara = suara.dropna(how="all", subset=list(kunci["soal"]))  # baris responden yang masih kosong
    tabel = {}
    for _, k in kunci.iterrows():
        pilihan = suara[k["soal"]].astype("string").str.strip().str.upper()
        if not pilihan.isin(list(HURUF)).all():
            raise ValueError(f"{k['soal']}: ada jawaban yang kosong atau bukan A, B, C, D")
        tabel[k["pasangan"]] = pilihan.map(lambda h: k[h]).value_counts()
    df = pd.DataFrame(tabel).reindex(METODE).fillna(0).astype(int)
    df["total"] = df.sum(axis=1)
    return df.rename_axis("metode"), len(suara)


def tulis_hasil(folder, out):
    """Dipanggil juga oleh run_all.py. Dilewati selama belum ada suara."""
    if not (folder / "suara.csv").exists():
        return
    df, n = hitung(pd.read_csv(folder / "suara.csv"), pd.read_csv(folder / "kunci.csv"))
    if n == 0:
        print("Tabel 'survei' dilewati: survei/suara.csv belum diisi")
        return
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "survei.csv")
    print(f"\n[survei] {n} responden\n{df.to_string()}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hitung", action="store_true")
    args = ap.parse_args()
    folder = AKAR / "survei"
    if args.hitung:
        return tulis_hasil(folder, AKAR / "results" / "tabel")

    cfg = yaml.safe_load((AKAR / "config.yaml").read_text(encoding="utf-8"))
    kunci = acak_urutan([p["id"] for p in cfg["pasangan"]], cfg["seed"])
    for k in kunci:
        sumber = AKAR / "results" / "komposit" / k["pasangan"]
        citra = [baca_rgb(sumber / (k[h].lower().replace(" + ", "_") + ".png")) for h in HURUF]
        simpan(folder / f"{k['soal']}.png", gambar_soal(citra))
    pd.DataFrame(kunci).to_csv(folder / "kunci.csv", index=False)
    if not (folder / "suara.csv").exists():  # suara yang sudah diisi tidak boleh tertimpa
        kosong = pd.DataFrame({"responden": [f"R{i}" for i in range(1, 6)]})
        kosong.reindex(columns=["responden", *(k["soal"] for k in kunci)]).to_csv(folder / "suara.csv", index=False)
    print("Selesai. Soal ada di", folder)


if __name__ == "__main__":
    main()

"""Penyejajaran foto acuan ke latar kosong, hanya untuk evaluasi.

HP bergeser sedikit dan exposure otomatis berubah di antara dua jepretan,
padahal PSNR/SSIM/LPIPS membandingkan piksel di posisi yang sama. Fungsi ini
meluruskan acuan (homografi) lalu menyamakan terangnya, tanpa mengubah file asli.
"""
import cv2
import numpy as np

from .citra import ke_uint8


def _abu(img):
    """Grayscale + CLAHE supaya titik khas tetap ketemu di area gelap."""
    return cv2.createCLAHE(clipLimit=3.0).apply(cv2.cvtColor(ke_uint8(img), cv2.COLOR_RGB2GRAY))


def kotak_valid(valid):
    """Persegi panjang terbesar (x, y, w, h) yang seluruhnya berisi piksel valid.

    Dicari baris demi baris dengan histogram tinggi kolom (largest rectangle in histogram).
    """
    tinggi = np.zeros(valid.shape[1], int)
    terbaik, kotak = 0, (0, 0, valid.shape[1], valid.shape[0])
    for y, baris in enumerate(valid):
        tinggi = np.where(baris, tinggi + 1, 0)
        tumpukan = []
        for x, t in enumerate(np.append(tinggi, 0)):
            awal = x
            while tumpukan and tumpukan[-1][1] >= t:
                awal, tt = tumpukan.pop()
                if tt * (x - awal) > terbaik:
                    terbaik, kotak = tt * (x - awal), (awal, y - tt + 1, x - awal, tt)
            tumpukan.append((awal, t))
    return kotak


def sejajarkan(acuan, latar, abaikan=None, min_inlier=30):
    """Luruskan acuan ke koordinat latar dan samakan exposure-nya.

    abaikan = mask piksel latar yang tidak boleh dipakai (di tempat objek berada).
    Hasil: (acuan_baru, kotak) dengan kotak = (x, y, w, h) area yang ada di kedua foto.
    """
    cv2.setRNGSeed(0)  # RANSAC memakai angka acak; seed membuat hasilnya selalu sama
    # 1. Titik khas (SIFT) di kedua foto, lalu pasangkan dengan ratio test Lowe
    sift = cv2.SIFT_create(contrastThreshold=0.01)
    kp_a, d_a = sift.detectAndCompute(_abu(acuan), None)
    kp_l, d_l = sift.detectAndCompute(_abu(latar), None)
    if d_a is None or d_l is None or len(kp_a) < 2 or len(kp_l) < 2:
        raise ValueError("Foto acuan tidak bisa disejajarkan: latar terlalu polos.")
    pasangan = [m for m, n in cv2.BFMatcher().knnMatch(d_a, d_l, k=2) if m.distance < 0.75 * n.distance]
    if len(pasangan) < min_inlier:
        raise ValueError("Foto acuan tidak bisa disejajarkan: titik yang cocok terlalu sedikit.")
    p_a = np.float32([kp_a[m.queryIdx].pt for m in pasangan])
    p_l = np.float32([kp_l[m.trainIdx].pt for m in pasangan])

    # 2. Homografi dengan RANSAC: pasangan yang tidak konsisten (mis. di objek) dibuang
    H, inlier = cv2.findHomography(p_a, p_l, cv2.RANSAC, 4.0)
    if H is None or inlier.sum() < min_inlier:
        raise ValueError("Foto acuan tidak bisa disejajarkan: geometri tidak konsisten.")
    h, w = latar.shape[:2]
    lurus = cv2.warpPerspective(acuan, H, (w, h), flags=cv2.INTER_LINEAR)
    valid = cv2.warpPerspective(np.ones((h, w), np.uint8), H, (w, h), flags=cv2.INTER_NEAREST) > 0
    valid = cv2.erode(valid.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0  # buang tepi hasil interpolasi

    # 3. Exposure: per kanal, cari k dan t sehingga k * acuan + t mendekati latar (kuadrat terkecil).
    #    Hanya piksel latar yang dipakai, karena di tempat objek kedua foto memang berbeda.
    pakai = valid if abaikan is None else valid & ~abaikan
    hasil = np.empty_like(lurus)
    for c in range(3):
        k, t = np.polyfit(lurus[..., c][pakai], latar[..., c][pakai], 1)
        hasil[..., c] = k * lurus[..., c] + t
    return np.clip(hasil, 0, 1), kotak_valid(valid)

"""Penempatan objek dan dua metode blending: feathering dan Poisson."""
import cv2
import numpy as np

from .citra import ke_uint8, ubah_ukuran


def kotak_objek(alpha, ambang=0.05):
    """Kotak pembatas objek: x0, y0, x1, y1 (x1 dan y1 eksklusif)."""
    ys, xs = np.nonzero(alpha > ambang)
    if len(ys) == 0:
        raise ValueError("Objek kosong: alpha hampir nol di semua piksel.")
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def tempatkan(layers, alpha, shape_bg, tinggi=0.6, x=0.5, y=0.95):
    """Skalakan dan geser tiap layer ke kanvas seukuran latar.

    tinggi = tinggi objek, x = tengah objek, y = dasar objek; semuanya pecahan ukuran latar.
    """
    H, W = shape_bg[:2]
    x0, y0, x1, y1 = kotak_objek(alpha)
    skala = tinggi * H / (y1 - y0)
    h, w = round(alpha.shape[0] * skala), round(alpha.shape[1] * skala)
    kiri = round(x * W - skala * (x0 + x1) / 2)
    atas = round(y * H - skala * y1)

    # Irisan antara citra yang digeser dan kanvas
    X0, Y0, X1, Y1 = max(kiri, 0), max(atas, 0), min(kiri + w, W), min(atas + h, H)
    if X0 >= X1 or Y0 >= Y1:
        raise ValueError("Posisi membuat objek keluar dari latar.")
    hasil = []
    for layer in layers:
        kecil = ubah_ukuran(layer, w, h)
        kanvas = np.zeros((H, W) + layer.shape[2:])
        kanvas[Y0:Y1, X0:X1] = kecil[Y0 - atas:Y1 - atas, X0 - kiri:X1 - kiri]
        hasil.append(kanvas)
    return hasil


def feathering(alpha, radius):
    """Haluskan tepi alpha dengan Gaussian blur. radius 0 = tidak diubah."""
    if radius == 0:
        return alpha
    return cv2.GaussianBlur(alpha, (2 * radius + 1, 2 * radius + 1), radius / 2)


def alpha_blend(F, B, alpha):
    """Persamaan compositing: I = alpha*F + (1-alpha)*B."""
    a = alpha[..., None]
    return a * F + (1 - a) * B


def poisson_blend(sumber, B, alpha, dilate=5, tersedia=None):
    """Poisson blending dengan cv2.NORMAL_CLONE.

    Di dalam mask, gradien hasil dibuat semirip mungkin dengan gradien sumber,
    sedangkan nilai di tepi mask dipaksa sama dengan latar B.
    tersedia = piksel kanvas yang benar-benar tertutup foto sumber.
    """
    mask = (alpha > 0.05).astype(np.uint8) * 255
    if dilate > 0:
        mask = cv2.dilate(mask, np.ones((2 * dilate + 1, 2 * dilate + 1), np.uint8))
    if tersedia is not None:
        mask[~tersedia] = 0  # jangan mengambil gradien dari luar foto sumber
    # Tepi kanvas tidak punya tetangga untuk syarat batas, jadi dikeluarkan dari mask
    mask[[0, -1], :] = 0
    mask[:, [0, -1]] = 0

    # OpenCV menaruh PUSAT kotak mask di titik ini, jadi objek tidak bergeser
    x, y, w, h = cv2.boundingRect(mask)
    pusat = (x + w // 2, y + h // 2)
    src = cv2.cvtColor(ke_uint8(sumber), cv2.COLOR_RGB2BGR)
    dst = cv2.cvtColor(ke_uint8(B), cv2.COLOR_RGB2BGR)
    hasil = cv2.seamlessClone(src, dst, mask, pusat, cv2.NORMAL_CLONE)
    return cv2.cvtColor(hasil, cv2.COLOR_BGR2RGB) / 255.0

"""Trimap dan closed-form matting (Levin dkk., 2008)."""
import cv2
import numpy as np
from pymatting import estimate_alpha_cf, estimate_foreground_ml


def trimap_dari_mask(mask, width):
    """Mask biner -> trimap: 1 = pasti objek, 0 = pasti latar, 0.5 = belum pasti.

    Erosi menyusutkan objek (sisanya pasti objek), dilasi melebarkannya
    (di luarnya pasti latar). Pita di antara keduanya dihitung oleh matting.
    """
    biner = (mask > 0.5).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * width + 1, 2 * width + 1))
    trimap = np.full(mask.shape, 0.5)
    trimap[cv2.erode(biner, kernel) == 1] = 1.0
    trimap[cv2.dilate(biner, kernel) == 0] = 0.0
    return trimap


def rapikan_trimap(trimap):
    """Bulatkan ke tepat 0, 0.5, atau 1 (nilai abu 128/255 tidak persis 0.5)."""
    return np.select([trimap < 0.1, trimap > 0.9], [0.0, 1.0], default=0.5)


def closed_form(image, trimap, epsilon=1e-7):
    """Hitung alpha dan warna objek F dari I = alpha*F + (1-alpha)*B.

    Asumsi color line: di jendela kecil, warna F dan B masing-masing terletak
    pada satu garis di ruang RGB, sehingga alpha linear terhadap warna I.
    Alpha diperoleh dengan meminimalkan alpha^T L alpha, dengan L matting
    Laplacian dan nilai trimap yang sudah pasti sebagai kendala.
    """
    if not (trimap == 1).any() or not (trimap == 0).any():
        raise ValueError("Trimap harus punya wilayah objek DAN latar. Kecilkan trimap_width atau periksa mask.")
    alpha = estimate_alpha_cf(image, trimap, laplacian_kwargs={"epsilon": epsilon})
    foreground = estimate_foreground_ml(image, alpha)
    return np.clip(alpha, 0, 1), np.clip(foreground, 0, 1)

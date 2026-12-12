"""Baca dan simpan citra. Konvensi di seluruh proyek: RGB, float, rentang 0..1."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

register_heif_opener()  # supaya foto .HEIC dari iPhone terbaca


def baca_rgb(path, max_side=None):
    """Baca foto, terapkan rotasi EXIF, lalu perkecil bila melebihi max_side."""
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if max_side and max(img.size) > max_side:
        s = max_side / max(img.size)
        img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    return np.asarray(img, dtype=np.float64) / 255.0


def baca_abu(path, shape=None):
    """Baca mask/trimap/alpha satu kanal; samakan ukurannya dengan shape (tinggi, lebar)."""
    img = ImageOps.exif_transpose(Image.open(path)).convert("L")
    if shape is not None and (img.height, img.width) != tuple(shape):
        rasio_mask, rasio_foto = img.width / img.height, shape[1] / shape[0]
        if abs(rasio_mask / rasio_foto - 1) > 0.02:
            raise ValueError(f"{path}: ukuran {img.width}x{img.height} tidak sebanding dengan foto {shape[1]}x{shape[0]}")
        img = img.resize((shape[1], shape[0]), Image.NEAREST)
    return np.asarray(img, dtype=np.float64) / 255.0


def ke_uint8(img):
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def simpan(path, img):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(ke_uint8(img)).save(path)


def ubah_ukuran(img, lebar, tinggi):
    mode = cv2.INTER_AREA if tinggi < img.shape[0] else cv2.INTER_LINEAR
    return cv2.resize(img, (lebar, tinggi), interpolation=mode)

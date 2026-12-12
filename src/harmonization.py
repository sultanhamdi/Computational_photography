"""Harmonization: samakan mean dan deviasi standar tiap kanal Lab (Reinhard dkk., 2001)."""
import warnings

import numpy as np
from skimage.color import lab2rgb, rgb2lab  # eksak; versi float OpenCV dibulatkan

# Warna di luar gamut sRGB memang dipotong ke 0..1 di harmonize()
warnings.filterwarnings("ignore", message=".*negative Z values")


def statistik_lab(img, bobot=None):
    """Mean dan deviasi standar L, a, b. Dengan bobot alpha, hanya objek yang dihitung."""
    lab = rgb2lab(img).reshape(-1, 3)
    w = np.ones(len(lab)) if bobot is None else bobot.reshape(-1)
    mean = np.average(lab, axis=0, weights=w)
    std = np.sqrt(np.average((lab - mean) ** 2, axis=0, weights=w))
    return mean, std


def harmonize(img, stat_fg, stat_bg, strength=1.0):
    """lab' = (lab - mean_fg) * std_bg/std_fg + mean_bg, lalu dicampur sesuai strength."""
    lab = rgb2lab(img)
    (mean_fg, std_fg), (mean_bg, std_bg) = stat_fg, stat_bg
    target = (lab - mean_fg) * (std_bg / np.maximum(std_fg, 1e-6)) + mean_bg
    return np.clip(lab2rgb((1 - strength) * lab + strength * target), 0, 1)

"""Metrik evaluasi alpha dan komposit."""
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

os.environ.setdefault("TORCH_HOME", str(Path(__file__).resolve().parent.parent / "weights"))


def sad_mse(alpha, acuan, unknown):
    """SAD (jumlah selisih absolut) dan MSE, hanya di piksel unknown."""
    if not unknown.any():
        raise ValueError("Tidak ada piksel unknown di crop ini; pindahkan crop ke tepi objek.")
    d = alpha[unknown] - acuan[unknown]
    return float(np.abs(d).sum()), float((d ** 2).mean())


@lru_cache(maxsize=1)
def model_lpips():
    import lpips
    return lpips.LPIPS(net="alex", verbose=False).eval()


def skor_lpips(a, b):
    import torch
    t = [torch.from_numpy(x).permute(2, 0, 1)[None].float() * 2 - 1 for x in (a, b)]
    with torch.no_grad():
        return float(model_lpips()(*t))


def psnr_ssim_lpips(hasil, acuan):
    return {
        "PSNR": float(peak_signal_noise_ratio(acuan, hasil, data_range=1.0)),
        "SSIM": float(structural_similarity(acuan, hasil, channel_axis=2, data_range=1.0)),
        "LPIPS": skor_lpips(hasil, acuan),
    }

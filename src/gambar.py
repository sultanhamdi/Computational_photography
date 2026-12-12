"""Grid perbandingan dan grafik."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def grid(path, panel, kolom=4):
    """panel = dict judul -> citra (RGB atau satu kanal)."""
    baris = -(-len(panel) // kolom)
    fig, axes = plt.subplots(baris, kolom, figsize=(4 * kolom, 3.6 * baris), squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ax, (judul, img) in zip(axes.flat, panel.items()):
        ax.imshow(np.clip(img, 0, 1), cmap="gray", vmin=0, vmax=1)
        ax.set_title(judul, fontsize=11)
    _simpan(fig, path)


def grafik_ablation(path, df):
    """Satu panel per metrik (skala SAD dan MSE berbeda), satu garis per crop."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, metrik in zip(axes, ["SAD", "MSE"]):
        for nama, g in df.groupby("crop"):
            ax.plot(g["trimap_width"], g[metrik], marker="o", linewidth=2, label=nama)
        ax.set_xlabel("trimap_width (piksel)")
        ax.set_ylabel(f"{metrik} (lebih kecil lebih baik)")
        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False)
    _simpan(fig, path)


def _simpan(fig, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)

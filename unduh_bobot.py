"""Unduh bobot AlexNet untuk metrik LPIPS ke folder weights/ (tidak di-commit)."""
from src.metrik import model_lpips

model_lpips()
print("Bobot LPIPS siap.")

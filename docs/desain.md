# Desain pipeline Track M

**Tujuan.** Menempelkan objek dari foto sendiri ke latar lain, membandingkan feathering dengan Poisson `NORMAL_CLONE`, dan tetap bisa dijalankan pada citra dan mask baru saat live demo.

**Alur.** foto + trimap -> closed-form matting -> alpha dan warna F -> penempatan di latar -> {tanpa, dengan} harmonization Lab -> {feathering, Poisson} -> 4 komposit -> metrik dan gambar.

**Keputusan**
- Closed-form matting memakai pymatting (pilihan mahasiswa). Alternatif menulis solver sendiri ditolak karena lebih lambat dan rawan bug dalam sisa waktu.
- Trimap data pribadi digambar manual (`buat_trimap.py`). Saat demo, trimap dibuat dari mask dengan erosi dan dilasi.
- Harmonization diuji pada kedua metode blending karena Poisson juga mengubah warna objek.
- Ablation: lebar wilayah unknown trimap, 5 nilai. Mask dasarnya adalah alpha dari trimap manual yang diambang 0.5. SAD/MSE selalu dihitung di wilayah unknown trimap manual supaya antar-nilai sebanding.
- `demo.py` dan `run_all.py` memakai fungsi pipeline yang sama.

**Di luar cakupan.** Survei responden, slide, video, serta teks analisis kasus gagal dan hipotesis vs. hasil (ditulis mahasiswa).

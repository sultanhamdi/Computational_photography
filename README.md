# Tugas CPMK 4: Matting & Compositing

EA234503 Visi Komputer, Institut Teknologi Sepuluh Nopember

## Penugasan NRP

NRP **5054241013**: D1 = 3, D2 = 1, D3 = 0

| Digit | Perhitungan | Metode |
|---|---|---|
| D1 = 3 | ganjil | Track M: alpha matte, feathering, harmonization Lab |
| D2 = 1 | 1 mod 3 = 1 | Poisson blending `cv2.NORMAL_CLONE` |
| D3 = 0 | 0 mod 2 = 0 | Closed-form matting dengan trimap buatan sendiri |

## Video demo

https://drive.google.com/file/d/1pq4k8QRkAIwsaY_6aZzoWbUWzRCGbT_K/view?usp=sharing

## Instalasi

Diuji dengan Python 3.12 di Windows.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python unduh_bobot.py
```

## Menjalankan

Semua tabel dan gambar (hasil di `results/`):

```powershell
python run_all.py
```

Citra dan mask baru (mask putih = objek):

```powershell
python demo.py --fg objek.jpg --mask mask.png --bg latar.jpg --feather 15 --trimap-width 20
```

Daftar parameter: `python demo.py --help`. Uji otomatis: `python -m pytest`.

Survei responden: `python survei.py` membuat soal berurutan acak di `survei/`. Setelah `survei/suara.csv` diisi, `python survei.py --hitung` (atau `run_all.py`) menulis jumlah suara ke `results/tabel/survei.csv`.

## Menambah data

1. Simpan foto asli dengan EXIF utuh di `data/raw/`.
2. Gambar trimap: `python buat_trimap.py data/raw/foto.jpg data/anotasi/foto_trimap.png`
3. Anotasi alpha acuan pada crop 200x200: `python buat_trimap.py data/raw/foto.jpg data/anotasi/foto_alpha1.png --crop X Y`
4. Daftarkan pasangan foto di `config.yaml`.

## Struktur

| Berkas | Isi |
|---|---|
| `src/matting.py` | Trimap dari mask, closed-form matting |
| `src/blending.py` | Penempatan objek, feathering, Poisson |
| `src/harmonization.py` | Pencocokan mean dan deviasi standar Lab |
| `src/pipeline.py` | Urutan lengkap, dipakai `run_all.py` dan `demo.py` |
| `src/metrik.py` | SAD, MSE, PSNR, SSIM, LPIPS |
| `survei.py` | Gambar soal survei, kunci, dan penghitungan suara |

## Izin foto

Semua foto di `data/raw/` saya potret sendiri di rumah pada 15-16 Desember 2026 dengan kamera HP, dan tidak ada yang dibuat dengan AI generatif. Tidak ada orang lain yang tampak di foto. Jari yang memegang kertas NRP di `bg_dark_nrp.jpg`, `obj_lampu_nrp.jpg`, dan `obj_mouse_nrp.jpg` adalah tangan saya sendiri, jadi tidak diperlukan izin dari pihak lain.

EXIF foto dibiarkan utuh sesuai ketentuan tugas, termasuk lokasi GPS. Repositori ini public, sehingga lokasi tersebut dapat dilihat siapa saja yang mengunduh fotonya.

Survei kualitatif diisi 10 responden secara sukarela lewat Google Form. Nama tidak wajib diisi, dan `survei/suara.csv` hanya menyimpan jawaban tanpa identitas.

# Deklarasi Penggunaan AI

| Kolom | Isi |
|---|---|
| Alat | Claude Code (model Claude Opus 5.5 dan Claude Sonnet 5.5) |
| Tujuan | Merangkum ketentuan tugas; merancang dan menulis kerangka proyek, pipeline, uji otomatis, dan penyejajaran foto acuan; memeriksa foto dan EXIF; membantu memahami trimap dan anotasi alpha; memeriksa ketepatan anotasi dan kelengkapan hasil `run_all.py`; membuat gambar survei, penghitung suara, kolase data, dan potongan alpha kasus gagal; menyusun draf slide presentasi dari template `Template Slide TC.pptx`; menyusun draf logbook, deklarasi ini, dan daftar pasangan foto |
| Prompt utama | "siapin kerangka proyek dan pipeline-nya"; "setuju, pakai pymatting, lanjut buat kodenya"; "ini udah ada alignment, soalnya impossible untuk align manual 1:1"; "isi logbook.md sesuai dengan tanggal commit ... sekaligus siapkan draf isi pasangan di config.yaml"; "cek lagi anotasi boneka"; "udah selesai run_all.py, cek hasilnya"; "siapin gambar surveinya sekalian lengkapi ai declra ama logbook"; "kasih aku deskripsi singkat untuk tugas responden nanti kumasukin di google form"; "lanjut" (menyusun slide); "pake template ini" (Template Slide TC) |
| Bagian dari AI (file dan baris) | Kode: `src/blending.py` (1-76), `src/citra.py` (1-43), `src/gambar.py` (1-41), `src/harmonization.py` (1-25), `src/matting.py` (1-38), `src/metrik.py` (1-38), `src/pipeline.py` (1-38), `src/sejajar.py` (1-73), `run_all.py` (1-148), `demo.py` (1-68), `buat_trimap.py` (1-105), `survei.py` (1-88), `unduh_bobot.py` (1-5), `tests/test_pipeline.py` (1-171), `tests/test_sejajar.py` (1-41), `tests/test_survei.py` (1-35), `config.yaml` (1-91). Dokumen: `README.md`, `docs/desain.md`, kerangka `HIPOTESIS.md`, draf `LOGBOOK.md` dari riwayat commit dan hasil pengujian, draf `AI_DECLARATION.md`, bagian izin foto di `README.md`, teks deskripsi Google Form survei, dan draf slide `presentasi/CPMK4_5054241013.pptx` (tata letak, tabel, grafik, teori, dan pengamatan; bagian analisis dikosongkan untuk saya) |
| Yang saya ubah | Kode dari AI tidak saya ubah secara manual; perubahan saya minta lewat prompt. Yang saya kerjakan sendiri: semua foto dan frame NRP; trimap 5 objek; anotasi alpha mouse dan boneka, termasuk menggambar ulang garis batasnya karena versi awal terlalu keluar dari tepi objek; isi `HIPOTESIS.md`; serta memotret ulang latar yellow di lokasi lain karena versi sebelumnya tidak memenuhi syarat EXIF. Saya juga meminta penyejajaran foto acuan dilakukan di kode, karena meluruskan HP secara manual sampai 1:1 tidak mungkin |

## Contoh saran AI yang salah atau kurang tepat

### 1. Perintah untuk shell yang salah

- **Saran AI:** Untuk mengganti nama empat foto di `data/raw/`, AI memberi perintah PowerShell `Rename-Item`. Terminal yang saya pakai di IDE adalah bash (Git Bash), jadi perintah itu tidak dikenal.
- **Cara saya mendeteksinya:** Saat dijalankan, keempat perintah gagal dengan pesan `bash: Rename-Item: command not found`. Saya kirim pesan error itu ke AI.
- **Cara saya memperbaikinya:** Perintah diganti dengan versi bash, `mv -n <nama lama> <nama baru>`. Opsi `-n` mencegah file yang sudah ada tertimpa. Setelah itu saya cek hasilnya dengan `ls data/raw`. Sejak itu, setiap perintah dari AI saya pastikan sesuai dengan shell yang sedang saya pakai.

### 2. Anotasi alpha dinilai sudah benar, padahal meleset

- **Saran AI:** AI memeriksa anotasi alpha mouse dan boneka, lalu menyatakan keduanya aman dan bisa langsung disimpan.
- **Cara mendeteksinya:** Saat anotasi dipakai untuk uji `run_all.py`, garis batas dibandingkan dengan kecerahan foto aslinya. Piksel di garis batas masih hampir seterang tembok (mouse 178 dengan tembok 190, boneka 171 dengan tembok 188), jadi garisnya sekitar 2 piksel di luar tepi objek. Pengukuran ini dilakukan oleh AI, yang kemudian mengoreksi penilaiannya sendiri.
- **Cara saya memperbaikinya:** Saya menggambar ulang garis batas kedua anotasi dengan `buat_trimap.py`. Setelah itu kecerahan di garis batas menjadi 140 (mouse) dan 141 (boneka), yaitu di peralihan objek dan tembok. SAD mouse turun dari 384 ke 211, boneka dari 794 ke 517. Patokan perbaikannya adalah foto, bukan nilai SAD.

# Deklarasi Penggunaan AI

| Kolom | Isi |
|---|---|
| Alat | Claude Code (model Claude Opus 5.5 dan Claude Sonnet 5.5) |
| Tujuan | Merangkum ketentuan tugas; merancang dan menulis kerangka proyek, pipeline, uji otomatis, dan penyejajaran foto acuan; memeriksa foto dan EXIF; membantu memahami trimap dan anotasi alpha; menyusun draf logbook dan daftar pasangan foto |
| Prompt utama | "siapin kerangka proyek dan pipeline-nya"; "setuju, pakai pymatting, lanjut buat kodenya"; "ini udah ada alignment, soalnya impossible untuk align manual 1:1"; "isi logbook.md sesuai dengan tanggal commit ... sekaligus siapkan draf isi pasangan di config.yaml" |
| Bagian dari AI | Versi awal seluruh `src/` (termasuk `src/sejajar.py`), `run_all.py`, `demo.py`, `buat_trimap.py`, `unduh_bobot.py`, `tests/`, `config.yaml` (termasuk draf daftar `pasangan`), `README.md`, `docs/desain.md`, kerangka `HIPOTESIS.md`, draf isi `LOGBOOK.md` yang disusun dari riwayat commit, dan draf contoh kesalahan AI di bawah |
| Yang saya ubah | <!-- TODO: perubahan dan alasannya --> |

## Contoh saran AI yang salah atau kurang tepat

- **Saran AI:** Untuk mengganti nama empat foto di `data/raw/`, AI memberi perintah PowerShell `Rename-Item`. Terminal yang saya pakai di IDE adalah bash (Git Bash), jadi perintah itu tidak dikenal.
- **Cara saya mendeteksinya:** Saat dijalankan, keempat perintah gagal dengan pesan `bash: Rename-Item: command not found`. Saya kirim pesan error itu ke AI.
- **Cara saya memperbaikinya:** Perintah diganti dengan versi bash, `mv -n <nama lama> <nama baru>`. Opsi `-n` mencegah file yang sudah ada tertimpa. Setelah itu saya cek hasilnya dengan `ls data/raw`. Sejak itu, setiap perintah dari AI saya pastikan sesuai dengan shell yang sedang saya pakai.

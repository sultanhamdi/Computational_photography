# Hipotesis

<!-- Isi dan commit SEBELUM menjalankan eksperimen pada foto sendiri. -->

Tanggal ditulis: 15 Desember 2026

## 1. Feathering vs. Poisson NORMAL_CLONE
- Metode yang saya perkirakan unggul: Poisson
- Pada kondisi apa: Saat warna dan pencahayaan gambar sumber dan target berbeda jauh, tapi tepi objeknya bersih.
- Alasan (teori): Feathering hanya menghaluskan pinggiran objek, jadi warna bagian dalamnya tetap terlihat belang. Poisson menyalin tekstur (gradien) objek lalu menyesuaikan warnanya secara otomatis dengan gambar target agar menyatu natural.

## 2. Pengaruh harmonization Lab
- Pada feathering: Sangat berpengaruh besar, hasil tempelan jadi jauh lebih menyatu.
- Pada Poisson: Pengaruhnya kecil, hanya sedikit mengurangi risiko warna luntur yang berlebihan.
- Alasan (teori): Ruang warna CIELAB memisahkan kecerahan dan warna, sehingga statistik warna sumber bisa langsung disamakan dengan target sebelum digabung. Feathering sangat membutuhkan ini karena ia tidak mengoreksi warna interior objek, sedangkan Poisson secara alami sudah melakukan adaptasi warna dan pencahayaan melalui penyelesaian persamaan gradien dari tepi target.

## 3. Closed-form matting pada tepi halus
- Bagian yang saya perkirakan berhasil dan gagal: Berhasil pada tepi halus (seperti rambut/bulu) yang warna foreground dan backgroundnya kontras. Gagal pada area di mana warna FG dan BG sangat mirip, atau BG memiliki tekstur yang terlalu ramai.
- Alasan (teori): Closed-form matting menggunakan asumsi Color Line Model, yaitu warna FG dan BG, masing-masing membentuk garis warna yang terpisah di ruang RGB. Jika warna FG dan BG mirip atau BG terlalu kompleks, asumsi lokal ini tidak lagi terpenuhi sehingga estimasi nilai transparansi menjadi ambigu.

## 4. Ablation lebar trimap (5, 10, 20, 40, 80 piksel)
- Perkiraan bentuk kurva SAD/MSE: Berbentuk seperti huruf U (tinggi di 5 piksel, turun ke titik terendah/optimal di sekitar 10–20 piksel, lalu naik terus secara signifikan pada 40 dan 80 piksel).
- Alasan (teori): ika trimap terlalu sempit (5 piksel), area unknown tidak cukup mencakup seluruh lebar tepi halus, sehingga piksel semi-transparan terpotong paksa menjadi FG/BG murni atau error tinggi. Sebaliknya, jika terlalu lebar (40–80 piksel), area unknown terlalu luas sehingga algoritma kekurangan referensi piksel FG/BG pasti di dekat objek, menyebabkan ambiguitas tinggi dan error (SAD/MSE) melonjak.

## Hipotesis vs. hasil
Ditulis 21 Desember 2026, setelah eksperimen (sama dengan slide 10 presentasi).

- H1 Salah. Feathering unggul: PSNR 21,22 vs 20,62 (mouse), survei 37 vs 13 suara.
- H2 Benar sebagian. Selisih mean Lab turun di 7 pasangan, tetapi PSNR dan suara ikut turun (feathering 37 menjadi 14).
- H3 Benar. Handuk krem di tembok krem dan mouse di meja gelap gagal (FG ≈ BG).
- H4 Salah. Kurva naik terus dan minimum di 5 px, bukan 10-20 px.

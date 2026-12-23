# Ketentuan penggunaan WebAPI BPS

Ringkasan ini ditulis dengan kata sendiri dari
[ketentuan penggunaan WebAPI BPS](https://webapi.bps.go.id/developer/), yang dibaca penuh pada 23 Desember 2026. Ini hasil
pembacaan, bukan pendapat hukum. Jika ada perbedaan, yang berlaku adalah teks BPS. BPS belum dimintai konfirmasi tentang
proyek ini.

| Pasal | Isinya secara ringkas | Yang dilakukan AcuanData |
|---|---|---|
| 2 | Satu kredensial berlaku untuk satu aplikasi yang terdaftar. | Panduan meminta tiap pengguna mendaftarkan aplikasinya sendiri untuk AcuanData. |
| 3 | Token tidak boleh diberikan, dipinjamkan, atau diterbitkan, termasuk di repo publik. | Tidak ada key bersama. Key tidak pernah masuk ke kode, tes, log, tautan, atau berkas hasil. Seluruh riwayat Git diperiksa otomatis. |
| 5 | Aplikasi wajib menampilkan kalimat sumber yang ditentukan BPS dan tidak boleh tampak resmi atau didukung BPS. | Kalimat "Layanan ini menggunakan API Badan Pusat Statistik (BPS)." ada di setiap hasil, di skill, dan di README. Nama dan ikon tidak memakai identitas BPS, dan setiap halaman menyatakan bahwa proyek ini independen. |
| 6 | Akses tidak boleh dijual atau diberikan kembali kepada pihak lain. Pemakaian komersial memerlukan persetujuan. | Server berjalan di komputer pengguna dengan key pengguna. Tidak ada server bersama di internet. README memberi tahu pengguna komersial. |
| 7 | Hasil olahan tidak boleh disebut produk resmi BPS. | Skill memisahkan data BPS, hitungan sendiri, dan interpretasi. |
| 8 | Data yang disimpan tidak boleh disajikan sebagai data terbaru bila sumbernya sudah diperbarui. | Setiap hasil membawa tanggal saat BPS benar-benar menjawab, dan menandai jawaban yang berasal dari simpanan. Simpanan dipakai paling lama tujuh hari. |
| 11 | Pengguna tidak memperoleh hak atas merek dan kekayaan intelektual BPS. | Logo BPS tidak dipakai. |

## Izin atas isi data

Izin memakai WebAPI berbeda dari izin memakai isi datanya. [Ketentuan penggunaan situs BPS](https://www.bps.go.id/id/term-of-use),
dibaca pada 23 Desember 2026, mengizinkan isi situsnya dipakai, disalin, disebarkan, dan diolah tanpa biaya, juga untuk
keperluan komersial, selama sumbernya disebut. Sitasinya memuat judul, tanggal akses, penulis bila ada, dan tautan
langsung. Pemakaian itu tidak boleh memberi kesan bahwa BPS mendukung atau terkait dengan pemakainya.

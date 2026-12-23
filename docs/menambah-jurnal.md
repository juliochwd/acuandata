# Menambah acuan jurnal atau kampus

Skill `riset-bps` membawa dua acuan siap pakai, JSTAR dan ASKS. Jurnal atau kampus lain bisa ditambahkan dengan pola yang
sama. Anda tidak harus bisa memprogram: langkah 1 sampai 3 hanya teks, dan sisanya bisa dibantu pengelola proyek.

Belum siap menulis berkasnya? Buka laporan
[Usulan jurnal atau kampus](https://github.com/juliochwd/acuandata/issues/new?template=jurnal-baru.yml) dan sertakan tautan
panduan penulisnya.

## 1. Baca sumber resminya

Buka panduan penulis, template, kebijakan AI, dan etika publikasi. Catat alamat dan tanggal bukanya. Baca juga beberapa
artikel terbaru untuk melihat kebiasaan yang tidak tertulis.

## 2. Tulis berkas acuan

Salin [journal-asks.md](../plugins/acuandata/skills/riset-bps/references/journal-asks.md) menjadi
`references/journal-<nama>.md`, lalu ganti isinya. Pertahankan tiga penanda:

| Penanda | Arti |
|---|---|
| **[W]** | Wajib menurut situs atau template |
| **[P]** | Kebiasaan artikel terbit yang Anda amati |
| **[S]** | Saran skill ini |

Aturan yang tidak ditemukan ditulis "belum ditemukan", bukan ditebak. Bila dua sumber resmi bertentangan, tulis keduanya.

Yang tidak boleh masuk: salinan panjang dari situs atau template, berkas artikel, dan nomor atau judul artikel yang disebut
mengandung kesalahan. Ringkas dengan kata sendiri dan beri tautan.

## 3. Tulis kerangka naskah

Salin [naskah-asks.md](../plugins/acuandata/skills/riset-bps/assets/naskah-asks.md) menjadi `assets/naskah-<nama>.md`.
Kerangka hanya memuat judul bagian dan petunjuk singkat. Tampilan akhirnya selalu memakai template resmi.

## 4. Tambahkan profil pemeriksa

Di [check_manuscript.py](../plugins/acuandata/skills/riset-bps/scripts/check_manuscript.py), tambahkan satu entri pada
`JOURNALS`: bagian yang wajib, panjang abstrak, jumlah kata kunci, jumlah rujukan, gaya sitasi, dan pernyataan AI. Isi hanya
yang benar-benar diatur jurnal itu.

## 5. Daftarkan dan uji

1. Tambahkan satu baris pada tabel jurnal di [SKILL.md](../plugins/acuandata/skills/riset-bps/SKILL.md).
2. Tambahkan tes di `tests/test_manuscript.py`: satu naskah yang benar tanpa temuan, dan satu naskah yang salah.
3. Jalankan pemeriksaan di [CONTRIBUTING.md](../CONTRIBUTING.md), lalu buka pull request.

Aturan jurnal berubah. Bila Anda menemukan ringkasan yang sudah tidak cocok dengan situsnya, laporkan dengan tautannya.

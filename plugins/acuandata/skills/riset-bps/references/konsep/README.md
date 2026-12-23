# Catatan konsep

Satu berkas per kelompok subjek, satu bagian `##` per konsep. `bps.py lookup concept "istilah"` mencarinya. Tabel nasional
menampilkan definisi dan jebakannya secara otomatis.

- Isinya ringkasan buatan AcuanData dari sumber BPS yang disebut di baris `Sumber:`, bukan teks BPS. Kutip sumbernya, setelah
  dibuka. Sebagian jebakan adalah akibat logis dari definisinya, jadi jangan dikutip sebagai pernyataan BPS.
- Angka di dalamnya hanya contoh cara membaca dan bisa sudah usang. Ambil angka dari tabel.

Baris di bawah judul, masing-masing satu baris:

| Baris | Isi |
|---|---|
| `Istilah lain:` | nama lain dan singkatan, dipisah titik koma |
| `Terkait:` | nama konsep lain di folder ini |
| `Tabel:` | ref tabel nasional yang judul, satuan, dan catatannya sudah dibaca, mis. `var:0000:192` |
| `Sumber:` | publikasi, metadata, atau catatan tabel yang benar-benar dibuka, dengan tanggal akses. Halaman PDF dihitung dari lembar pertama berkas |

Setelah itu paragraf `**Definisi.**`, rumus, satuan, perubahan metode, dan terakhir `**Jebakan.**`.

Dua daftar melengkapinya:

- `tabel.csv` memuat tabel nasional lain. Kolom `konsep` diisi dari **judul** tabel saja, sehingga hasilnya selalu diberi
  keterangan belum dipastikan. Kolom kosong berarti tabel itu belum dapat dijelaskan; jangan menebak dari judulnya. Bila sebuah
  tabel sudah dibaca catatannya, pindahkan ref-nya ke baris `Tabel:`.
- `sirusa.csv` memuat nama, satuan, dan alamat halaman metadata indikator BPS (SIRuSa). Halaman itu boleh dirujuk, tetapi isinya
  tidak disalin ke sini. Definisi pada halaman berstatus `terbatas` tidak ditampilkan BPS kepada publik.

## Belum ditemukan

Untuk hal berikut sumber resminya belum ditemukan. Katakan demikian, jangan mengisinya dengan ingatan.

- Batas 12 dan 17 persen untuk menilai ketimpangan menurut kriteria Bank Dunia.
- Rumus lengkap Indeks Pemberdayaan Gender (IDG), Indeks Tendensi Bisnis, dan Indeks Tendensi Konsumen.
- Penyusun, skala, dan metode Indeks Hak Asasi Manusia Indonesia.
- Jenis pajak yang tercakup dalam rasio pajak.
- Definisi rinci dan hasil Sensus Ekonomi 2026.
- Rumus kebutuhan pelayanan kesehatan yang tidak terpenuhi (SDGs 3.8.1.(a)).
- Metode penyusunan stok kapital, dan arti rinci tabel PMTB per sektor institusi.
- Arti tanda bintang pada nomor indikator SDGs.
- Tabel khusus provinsi dan kabupaten/kota. Catatan di sini hanya untuk tabel nasional.

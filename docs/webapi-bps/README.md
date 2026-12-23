# Catatan dokumentasi WebAPI BPS

WebAPI BPS adalah layanan resmi Badan Pusat Statistik untuk membaca data statistik lewat program. Folder ini berisi catatan proyek AcuanData tentang layanan itu: apa yang tertulis di dokumentasi, dan apa yang benar-benar terjadi saat dipakai.

> **Ini ringkasan tidak resmi.** Catatan ini ditulis dengan kata sendiri oleh proyek AcuanData. BPS tidak menulis, memeriksa, atau mendukungnya. Bila ada perbedaan, dokumentasi BPS yang berlaku.

- **Tanggal baca dan uji:** 23 Desember 2026 (2026-12-23)
- **Versi dokumentasi:** 1.0.0
- **Cakupan:** 59 dari 59 endpoint, 27 di antaranya dipakai AcuanData

## Isi folder

| Berkas | Isi |
|---|---|
| [endpoint.md](endpoint.md) | Semua endpoint: guna, parameter, nilai yang boleh, bentuk jawaban, dan apakah AcuanData memakainya |
| [aturan-umum.md](aturan-umum.md) | Kunci API, halaman, batas permintaan, galat, simpanan, bahasa, dan perubahan platform |
| [perilaku-nyata.md](perilaku-nyata.md) | 48 catatan perbedaan antara dokumentasi dan kenyataan, dengan contoh jawaban |
| [ketentuan.md](ketentuan.md) | Ketentuan penggunaan, dicatat terpisah |

Mulai dari mana:

- **Menambah endpoint baru ke kode:** baca `endpoint.md`, lalu cari nomornya di `perilaku-nyata.md`.
- **Jawaban API terlihat aneh:** baca bagian Galat di `aturan-umum.md`.
- **Angka tidak cocok dengan situs BPS:** baca `perilaku-nyata.md`.

## Sumber

| Sumber | Alamat |
|---|---|
| Halaman dokumentasi | <https://webapi.bps.go.id/documentation/> |
| Spesifikasi OpenAPI | <https://webapi.bps.go.id/documentation/openapi.yaml> |
| Panduan (8 berkas) | `https://webapi.bps.go.id/documentation/docs/<nama>.md` |
| Portal pengembang | <https://webapi.bps.go.id/developer> |

Nama panduan: `getting-started`, `authentication`, `recipes`, `pagination-and-limits`, `errors`, `sdgs-sdds-catalog`, `platform-update`, `changelog`.

OpenAPI adalah format baku untuk menjelaskan API dalam satu berkas. Berkas aslinya sengaja tidak disalin ke repo ini. Unduh dari alamat di atas bila diperlukan.

## Dasar tiap pernyataan

- **Dokumentasi:** dibaca dari berkas di atas.
- **Jawaban asli:** sekitar 90 jawaban yang disimpan saat pengujian. Berkasnya tidak ikut repo, tetapi potongan pentingnya dikutip di `perilaku-nyata.md`.
- **Rekaman uji:** jawaban asli di `tests/fixtures/`, lengkap dengan alamat permintaan dan kode HTTP. Ini ada di repo dan bisa diperiksa siapa saja.
- **Catatan pengujian:** hal yang terlihat saat pengujian tetapi jawabannya tidak disimpan. Selalu ditandai "dari catatan pengujian, tanpa contoh tersimpan".

Sebelas endpoint belum punya contoh jawaban. Daftarnya ada di tabel ringkasan `endpoint.md`.

## Mengulang pemeriksaan

Lakukan ini bila BPS mengubah dokumentasi atau bila tes langsung mulai gagal.

### 1. Hitung endpoint

Unduh `openapi.yaml` ke folder sementara di luar repo, lalu jalankan dari folder utama repo:

```bash
curl -sSo /tmp/openapi.yaml https://webapi.bps.go.id/documentation/openapi.yaml
ruby -ryaml -rdate -e '
  spec = YAML.load(File.read(ARGV[0]), permitted_classes: [Date, Time]) rescue YAML.load(File.read(ARGV[0]))
  notes = File.read(ARGV[1], encoding: "UTF-8")
  paths = spec["paths"].keys
  missing = paths.reject { |path| notes.include?("`GET #{path}`") }
  puts "jumlah: #{paths.size}", "belum dicatat: #{missing.size}", missing
' /tmp/openapi.yaml docs/webapi-bps/endpoint.md
```

Hasil pada 23 Desember 2026: jumlah 59, belum dicatat 0.

Jangan menghitung dengan `grep '^  /'`. Hasilnya 58, karena satu jalur yang panjang (`sensus/id/41`) ditulis dengan bentuk YAML lain.

### 2. Bandingkan isi

Pemeriksaan di atas hanya mencari jalur baru. Parameter, nilai yang boleh, dan field jawaban harus dibaca ulang di `openapi.yaml`. Baca juga `changelog.md` dan `platform-update.md` dari BPS.

### 3. Uji perilaku nyata

- `uv run pytest` memakai rekaman dan tidak menghubungi BPS.
- `uv run pytest -m live` menghubungi BPS dan membutuhkan kunci API.
- `uv run pytest --record` merekam jawaban yang belum ada di `tests/fixtures/`. Untuk memperbarui sebuah rekaman, hapus berkasnya lebih dulu.

Untuk baris yang tidak tercakup tes, kirim ulang permintaannya satu per satu. Batas permintaan berlaku per kunci, jadi beri jeda.

### 4. Perbarui catatan

- Ganti tanggal uji hanya pada baris yang benar-benar diuji ulang.
- Hapus baris yang sudah tidak berlaku, dan periksa kode yang bergantung padanya.
- Simpan contoh jawaban yang pendek dan asli.
- Tulis `<BPS_API_KEY>` untuk kunci dan TOKEN untuk nilai `f` pada tautan unduhan BPS.

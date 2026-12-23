# AcuanData

**Data resmi BPS untuk skripsi, tesis, disertasi, dan artikel jurnal, lewat asisten AI.** Bertanyalah dengan bahasa
sehari-hari. Jawabannya membawa angka dari tabel BPS, satuan, tautan sumber, tanggal akses, dan hal yang perlu diwaspadai.
Tidak perlu bisa memprogram.

[Mulai](#mulai) · [Contoh](#contoh) · [Aplikasi yang didukung](#aplikasi-yang-didukung) · [English](README.en.md)

## Mulai

Buka aplikasi AI di komputer Anda (Claude Code, Codex, OpenCode, atau Pi), mulai percakapan baru, lalu tempelkan kalimat ini:

```
Tolong pasang AcuanData di aplikasi ini. Ikuti petunjuk di https://raw.githubusercontent.com/juliochwd/acuandata/main/INSTALL_FOR_AGENTS.md. Jelaskan dulu apa yang akan ditambahkan, lalu tunggu persetujuan saya.
```

AI yang mengerjakan sisanya: memasang, meminta API key BPS lewat jendela kecil (bukan di percakapan), lalu mengambil satu
angka untuk membuktikan bahwa semuanya berfungsi. Key itu gratis, dan [cara mendapatkannya](#api-key-bps) ada di bawah.

Di **Claude Desktop** kalimat yang sama membuat AI memandu Anda langkah demi langkah. Di browser dan ponsel AcuanData tidak bisa
dipakai. Bila ingin memasang sendiri, lihat [Pemasangan](#pemasangan).

> **Layanan ini menggunakan API Badan Pusat Statistik (BPS).** AcuanData adalah proyek pribadi. Pembuatnya
> pegawai BPS, tetapi AcuanData bukan produk resmi BPS, tidak mewakili BPS, dan tidak didukung oleh BPS atau Anthropic.

**Status:** versi 0.1.0, masih diuji. Lihat [hasil uji per aplikasi](#aplikasi-yang-didukung).

## Contoh

> **Bagaimana perkembangan persentase penduduk miskin Jawa Timur lima tahun terakhir? Sertakan sumber dan hal yang perlu saya
> perhatikan saat membandingkannya.**
>
> | Periode | Penduduk miskin (%) | Perubahan (poin persentase) |
> |---|---:|---:|
> | Maret 2022 | 10,38 | |
> | Maret 2023 | 10,35 | −0,03 |
> | Maret 2024 | 9,79 | −0,56 |
> | Maret 2025 | 9,50 | −0,29 |
> | Maret 2026 | 9,06 | −0,44 |
>
> - Bandingkan Maret dengan Maret. Data September 2023 tidak tersedia karena Susenas September 2023 tidak dilaksanakan.
> - Selisih kecil seperti 0,03 poin persentase belum tentu bermakna secara statistik.
>
> Badan Pusat Statistik. (2026).
> [*Persentase Penduduk Miskin (P0) Menurut Provinsi dan Daerah*](https://www.bps.go.id/id/statistics-table/2/MTkyIzI=/persentase-penduduk-miskin-p0-menurut-provinsi-dan-daerah.html).
> Diakses 23 Desember 2026.

Jawaban ini diberikan Codex dengan AcuanData pada 23 Desember 2026, lalu dipersingkat. Angkanya sudah dicocokkan dengan tabel
BPS; kolom perubahan adalah hitungan.

Pertanyaan lain yang bisa dicoba:

- Variabel BPS apa yang cocok untuk mengukur ketimpangan antarkabupaten di Sulawesi Selatan? Jelaskan definisi dan ketersediaan
  tahunnya.
- Bandingkan tingkat pengangguran terbuka Papua dan Indonesia, lalu periksa apakah ada perubahan metode dalam deretnya.
- Kabupaten atau kota mana yang persentase penduduk miskinnya paling tinggi? Simpan daftar lengkapnya untuk Excel.
- Tampilkan nilai ekspor kopi Indonesia per bulan tahun 2025 beserta kode HS yang dipakai.
- Periksa naskah artikel saya sebelum dikirim ke jurnal.

## Yang membuatnya aman untuk karya ilmiah

- **Tidak mengarang angka.** Data yang kosong dilaporkan sebagai kosong.
- **Setiap angka punya asal-usul:** judul tabel, ID, wilayah, periode, satuan, tautan sumber, dan tanggal akses.
- **Memberi peringatan** saat tahun dasar, metode, status angka, atau batas wilayah berubah di tengah deret waktu.
- **Memisahkan** data BPS, hitungan sendiri, dan tafsiran.
- **Tidak menebak nama.** Permintaan untuk Niger tidak dijawab dengan angka Nigeria, dan permintaan untuk Bandung disertai
  peringatan bahwa ada Kabupaten Bandung dan Kota Bandung.
- **Bisa diulang.** Data disimpan sebagai berkas Excel dan CSV, bersama sitasi untuk Mendeley atau Zotero dan catatan
  sumbernya.

## Isi proyek

AcuanData terdiri atas dua lapisan yang saling melengkapi:

- **Server MCP** adalah program kecil di komputer Anda yang mengambil data dari BPS. MCP (Model Context Protocol)
  adalah cara baku menghubungkan aplikasi AI dengan sumber data.
- **Skill `riset-bps`** adalah panduan kerja yang dibaca AI: cara memilih indikator, memeriksa data, menulis sitasi, dan
  menyusun naskah untuk jurnal atau kampus mana pun. Aturan jurnal JSTAR dan ASKS sudah disertakan.

Skill juga membawa skrip sendiri, jadi tetap berguna di aplikasi yang belum mendukung MCP.

## Pemasangan

### API key BPS

Daftarkan satu aplikasi di <https://webapi.bps.go.id/developer/>. BPS tidak mengizinkan satu key dipakai bersama. Jangan
menempelkan key di percakapan dengan AI. Contoh isian pendaftarannya:

| Isian | Contoh |
|---|---|
| Application Title | AcuanData |
| Application URL | `https://github.com/juliochwd/acuandata`, atau halaman Anda sendiri |
| Type of Application | Web Application |
| Information | Pemakaian pribadi nonkomersial. Mencari, mengambil, dan mengutip data BPS lewat asisten AI untuk skripsi. |

### Claude Code

```
/plugin install acuandata --marketplace juliochwd/acuandata
```

Isi key saat diminta. Server hanya memerlukan Python 3.9 atau lebih baru dan tidak mengunduh paket apa pun.

- **macOS:** jalankan `python3 --version` di Terminal satu kali sebelum memasang. Bila Python belum ada, macOS menawarkan
  *command line developer tools* dari Apple. Pilih **Install**, lalu tunggu sampai selesai. Tanpa itu server tidak dapat
  dijalankan, dan pesannya berisi `xcrun: error` atau `python3: command not found`.
- **Windows:** pasang dulu [Python install manager](https://www.python.org/downloads/windows/).

### Claude Desktop

Tidak perlu terminal dan tidak perlu memasang Python. Unduh berkas `.mcpb` dari
[halaman rilis](https://github.com/juliochwd/acuandata/releases/latest), seret ke halaman **Extensions** di pengaturan, lalu isi key. Langkah lengkapnya, termasuk memasang panduan
risetnya, ada di [docs/pemasangan.md](docs/pemasangan.md#claude-desktop).

### Codex dan ChatGPT desktop

```
codex plugin marketplace add juliochwd/acuandata
codex plugin add acuandata@acuandata
```

Python diperlukan seperti pada Claude Code. Cara menyimpan key ada di [docs/pemasangan.md](docs/pemasangan.md#menyimpan-key).

### OpenCode dan Pi

Langkahnya ada di [docs/pemasangan.md](docs/pemasangan.md#opencode-dan-pi).

## Aplikasi yang didukung

Sebuah aplikasi ditulis "teruji" hanya jika sudah dicoba dengan pertanyaan nyata.

| Aplikasi | Server MCP | Skill | Status |
|---|---|---|---|
| Codex CLI | Ya | Ya | Teruji, 127 pertanyaan |
| OpenCode | Ya | Ya | Teruji, 14 pertanyaan; 3 tidak selesai dalam batas waktu |
| Claude Code | Ya | Ya | Server tersambung di macOS dan Windows; teruji, 63 pertanyaan, 5 di antaranya lewat server |
| Pi | Ya | Ya | Server tersambung; belum dicoba dalam percakapan |
| ChatGPT desktop | Ya | | Memakai pengaturan Codex; belum dicoba di aplikasinya |
| Claude Desktop | Ya | Ya | Berkasnya lolos pemeriksaan format; belum dicoba di aplikasinya |
| Claude dan ChatGPT di browser atau ponsel | Tidak | | Server ini berjalan di komputer Anda |

Pada 55 pertanyaan yang mudah dijawab salah, jawaban benar naik dari 44 menjadi 54 di Codex dan dari 46 menjadi 55 di Claude Code
ketika AcuanData dipakai. Rincian, batas uji itu, dan hal yang belum diuji ada di [docs/pengujian.md](docs/pengujian.md).

## Alat yang tersedia

| Tool | Kegunaan |
|---|---|
| `bps_search` | Mencari tabel, publikasi, berita resmi statistik, dan berita |
| `bps_browse` | Melihat apa saja yang tersedia pada suatu topik |
| `bps_lookup` | Mencari kode wilayah, barang (HS), pelabuhan, dan negara, serta arti sebuah indikator |
| `bps_describe` | Memeriksa tahun, satuan, label, dan catatan sebuah tabel |
| `bps_get_data` | Mengambil angka, termasuk peringkat wilayah tertinggi dan terendah |
| `bps_get_trade` | Mengambil data ekspor dan impor |
| `bps_get_document` | Membuka keterangan publikasi atau siaran pers |
| `bps_save_dataset` | Menyimpan data ke Excel dan CSV, beserta sitasi RIS dan catatan sumbernya |

## Batasan

- BPS menentukan apa yang terbit. Angka di bawah tingkat kecamatan jarang ada, dan data mikro survei seperti Susenas
  tidak tersedia di WebAPI.
- Hasil olahan bukan lagi produk resmi BPS.
- Pilihan metode dan tanggung jawab akademik tetap pada penulis.
- Pemakaian komersial memerlukan persetujuan BPS.

## Dokumen lain

- [Catatan dokumentasi WebAPI BPS](docs/webapi-bps/README.md), termasuk perbedaan antara dokumentasi dan perilaku nyata
- [Ketentuan penggunaan BPS](docs/webapi-bps/ketentuan.md) dan cara AcuanData mematuhinya
- [Hasil pengujian](docs/pengujian.md), termasuk yang belum diuji
- [Ekstensi pustaka](extensions/library/README.md), tambahan pilihan untuk bertanya tentang isi publikasi BPS dalam PDF
- [Menambah acuan jurnal atau kampus](docs/menambah-jurnal.md)
- [Ketentuan penggunaan](TERMS.md), [privasi](PRIVACY.md), [keamanan](SECURITY.md), [cara berkontribusi](CONTRIBUTING.md), dan
  [riwayat perubahan](CHANGELOG.md)

## Lisensi

Kode berlisensi [MIT](LICENSE). Data adalah milik BPS dan mengikuti ketentuan BPS.

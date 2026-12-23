# Pustaka AcuanData

[English](README.en.md)

Ekstensi pilihan untuk [AcuanData](../../README.md). Ekstensi ini mencari **isi publikasi BPS** yang Anda tambahkan sebagai
PDF, sekaligus catatan konsep milik AcuanData, lalu memberikan potongan teksnya kepada asisten AI beserta judul, halaman, dan
sumbernya. AcuanData bekerja penuh tanpa ekstensi ini.

> Angka tidak pernah diambil dari sini. Tabel di dalam PDF dilewati, dan angka tetap dibaca lewat `bps_get_data`.

## Perlukah saya memasangnya?

| Kebutuhan | Cukup AcuanData | Perlu ekstensi ini |
|---|---|---|
| Mencari tabel dan mengambil angka | Ya | |
| Arti indikator, perubahan metode, kesalahan yang lazim | Ya, lewat `bps_lookup` | |
| Bertanya tentang isi publikasi, misalnya metodologi dalam sebuah PDF | | Ya |

## Cara kerjanya

1. **Pencarian kata** mencocokkan istilah. Cara ini selalu tersedia, tanpa model dan tanpa internet.
2. **[LightRAG](https://github.com/HKUDS/LightRAG)** mencari teks yang maknanya mirip dan konsep yang berkaitan. Ini yang
   disebut RAG (*retrieval-augmented generation*): AI membaca potongan teks yang relevan dulu, baru menjawab.
3. Kedua hasil digabungkan. Catatan dan halaman publikasi ditampilkan berdampingan.

Untuk membandingkan makna, teks diubah menjadi deretan angka oleh sebuah model:

| Model | Dipakai bila | Syarat |
|---|---|---|
| multilingual-e5-small di komputer Anda | Selalu, ini bawaannya | Unduhan 135 MB, sekali saja |
| Nemotron 3.5 Embed 8B dan Rerank 8B milik NVIDIA, lewat OpenRouter | Anda memilihnya | API key OpenRouter dan `ACUANDATA_LIBRARY_MODELS=nemotron` |

Bila Nemotron gagal, model di komputer menggantikannya. Bila itu pun tidak ada, pencarian kata tetap berjalan. Setiap hasil menyebut cara yang dipakai di `method` dan yang tidak
tersedia di `warnings`. Indeks dibuat tanpa model bahasa, jadi tidak ada biaya token.

## Pemasangan

Siapkan [uv](https://docs.astral.sh/uv/getting-started/installation/) dan salinan repo ini, misalnya di `~/acuandata`.

```bash
# Unduh model dan siapkan indeks.
uv run --project ~/acuandata/extensions/library --frozen --no-dev acuandata-library setup
```

Lalu daftarkan servernya. Di Claude Code:

```bash
claude mcp add acuandata-library -- uv run --project ~/acuandata/extensions/library --frozen --no-dev acuandata-library serve
```

Di aplikasi lain, pakai perintah yang sama dengan cara di [docs/pemasangan.md](../../docs/pemasangan.md#opencode-dan-pi).

## Pemakaian

Minta AI, misalnya: *"Tambahkan publikasi Penghitungan dan Analisis Kemiskinan Makro 2023 ke pustaka, lalu jelaskan cara BPS
menghitung garis kemiskinan makanan. Sebutkan halamannya."*

| Alat | Kegunaan |
|---|---|
| `bps_search_library` | Mencari catatan konsep dan halaman publikasi |
| `bps_add_publication` | Menambahkan PDF dari bps.go.id, lewat tautan yang diberikan `bps_get_document`. Alat ini tidak menerima berkas dari komputer Anda |
| `bps_remove_publication` | Menghapus publikasi, misalnya karena ditarik BPS |
| `bps_library_status` | Melihat isi pustaka dan model yang siap |

Fungsi yang sama tersedia di terminal: `acuandata-library search|add|remove|status`. PDF publikasi BPS yang sudah ada di
komputer Anda hanya dapat ditambahkan dari sana, oleh Anda sendiri. Perintah `add` menjelaskan ke mana teksnya dapat
terkirim, lalu menunggu jawaban Anda, dan menolak bila dijalankan tanpa terminal. Berkas itu harus memuat nama BPS dan nomor katalog
atau publikasi di halaman awalnya. Nomor halaman adalah urutan halaman di
PDF, yang bisa berbeda dari nomor tercetak.

## Nemotron lewat OpenRouter (pilihan)

Tanpa bagian ini, tidak ada teks yang keluar dari komputer Anda, juga bila Anda sudah memiliki key OpenRouter untuk keperluan lain.

Nemotron tidak menjadi bawaan karena dua alasan. Layanan gratisnya tidak menjawab satu pun permintaan kami pada 23 Desember 2026,
antara pukul 12.38 dan 15.35 UTC. NVIDIA juga dapat menyimpan teks yang dikirim. Mutunya belum terukur.

Untuk memakainya, simpan key Anda (ketikan tidak tampil di layar), lalu atur `ACUANDATA_LIBRARY_MODELS=nemotron` pada server:

```bash
uv run --project ~/acuandata/extensions/library --frozen --no-dev acuandata-library key
```

- Setiap pengguna memakai key sendiri dari <https://openrouter.ai/settings/keys>. Key dibaca dari `OPENROUTER_API_KEY` atau
  `~/.config/acuandata/openrouter_api_key`, dan hanya dikirim ke `openrouter.ai`.
- **Hanya model gratis yang dipanggil.** Nama model harus berakhiran `:free`. Bila sebuah jawaban menyebut biaya, OpenRouter
  tidak dipakai lagi sampai server dijalankan ulang.
- OpenRouter membatasi model gratis pada 20 permintaan per menit, dan 50 per hari, atau 1.000 per hari bila Anda pernah
  membeli paling sedikit 10 kredit. Satu pencarian baru memakai paling banyak dua permintaan. Pertanyaan yang sama tidak
  dihitung lagi. Indeks catatan memerlukan sekitar 16 permintaan, dan sebuah publikasi 250 halaman sekitar 10.
- Bila kuota habis, model di komputer Anda menggantikan sampai kuota pulih.
- **Pertanyaan, catatan, dan teks publikasi yang Anda tambahkan dikirim ke OpenRouter dan NVIDIA.** Untuk model gratis ini,
  NVIDIA mencatat pemakaian dan dapat memakainya untuk memperbaiki produknya. Jangan memasukkan data pribadi atau rahasia.

## Hasil uji

Diukur pada 23 Desember 2026 dengan model lokal, 257 konsep, dan empat publikasi BPS (1.702 potongan teks). Hitungannya
adalah pertanyaan yang jawabannya ada di antara empat catatan atau empat halaman teratas.

| Kumpulan pertanyaan | Kata sehari-hari: tanpa model | dengan LightRAG | Disertai istilah BPS: tanpa model | dengan LightRAG |
|---|---|---|---|---|
| Konsep, ditulis untuk ekstensi ini (140) | 104 | 111 | 137 | 139 |
| Jebakan, ditulis penyusun catatan (55) | 53 | 52 | 55 | 55 |
| Halaman publikasi yang diambil acak (31) | 26 | 28 | 30 | 31 |

- **Istilah BPS paling menentukan.** Karena itu alat pencarinya meminta AI menuliskannya di `keywords`.
- LightRAG membantu sedikit, terutama pada pertanyaan berbahasa sehari-hari. Selisihnya kecil untuk jumlah soal ini.
- Untuk catatan konsep saja, `bps_lookup` milik AcuanData sama baiknya.
- Pencarian memerlukan 20 sampai 40 milidetik. Indeks catatan siap dalam 12 sampai 17 detik, dan empat publikasi dalam
  sekitar satu menit.

**Batas uji ini.** Pertanyaan konsep dan publikasi serta semua istilah BPS ditulis oleh pengembang, dan kebenarannya dinilai
dari judul atau halaman, bukan dari jawaban akhir AI. **Model Nemotron belum diukur**, karena layanannya di NVIDIA gagal
menjawab sepanjang pengujian. Pengukuran ini dijalankan di Linux. Tes kodenya juga lolos di macOS dan Windows.

**Dicoba di aplikasi** pada macOS: Claude Code melaporkan servernya tersambung, dan lima pertanyaan diajukan di Codex bersama
AcuanData. Hasilnya ada di [docs/pengujian.md](../../docs/pengujian.md#ekstensi-pustaka). Aplikasi lain belum dicoba.

Ulangi pengukurannya dengan `uv run python evaluation/run.py`.

## Data di komputer Anda

| Isi | Tempat |
|---|---|
| Teks publikasi yang Anda tambahkan | `~/.local/share/acuandata/library` |
| Model dan indeks | `~/.cache/acuandata/library` |
| Key OpenRouter | `~/.config/acuandata/openrouter_api_key` |

Di Windows, dua yang pertama ada di `%LOCALAPPDATA%\acuandata\library`. Indeks dapat dihapus kapan saja dan akan dibuat lagi.
Teks publikasi adalah milik BPS. Jangan membagikan folder itu.

## Pengaturan

| Variabel | Kegunaan |
|---|---|
| `OPENROUTER_API_KEY` | Key OpenRouter. Mengalahkan berkas pribadi. |
| `ACUANDATA_LIBRARY_MODELS` | `local` (bawaan) untuk model di komputer, atau `nemotron` untuk mendahulukan Nemotron |
| `ACUANDATA_KNOWLEDGE` | Folder lain berisi catatan Markdown, dipisah `:` (Windows `;`) |

## Lisensi

[MIT](../../LICENSE). LightRAG dan multilingual-e5-small juga berlisensi MIT. Model Nemotron mengikuti ketentuan NVIDIA dan
OpenRouter. Ekstensi ini bukan produk resmi BPS, NVIDIA, atau OpenRouter.

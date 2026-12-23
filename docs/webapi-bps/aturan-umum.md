# Aturan umum WebAPI BPS

Berkas ini merangkum aturan yang berlaku untuk semua endpoint: kunci, bentuk alamat, halaman, batas permintaan, galat, simpanan, dan bahasa. Sumbernya panduan BPS yang dibaca pada 23 Desember 2026. Bagian "Kenyataan" berasal dari pengujian pada tanggal yang sama, dan rinciannya ada di [perilaku-nyata.md](perilaku-nyata.md).

## Dasar

- Alamat pokok: `https://webapi.bps.go.id`.
- Semua endpoint memakai metode `GET`. Layanan ini hanya untuk membaca.
- Semua jawaban seharusnya JSON. Kenyataannya, sebagian galat berupa halaman HTML di dalam JSON ([#29](perilaku-nyata.md#n29), [#32](perilaku-nyata.md#n32)).
- Versi yang tertulis di `openapi.yaml`: 1.0.0.

## Kunci API

Kunci API adalah teks rahasia yang mengenali pengguna. Kunci dibuat di portal pengembang, `https://webapi.bps.go.id/developer`. Satu pengguna bisa memegang dua sampai tiga kunci.

### Dua cara mengirim kunci

| Layanan | Cara | Contoh |
|---|---|---|
| `/v1/api/…` dan `/v1/searching/…` | Bagian terakhir alamat | `/v1/api/domain/type/all/key/<BPS_API_KEY>` |
| `/v1/sdgs…` | Header HTTP bernama `Token` | `Token: <BPS_API_KEY>` |

Header HTTP adalah keterangan yang dikirim bersama permintaan, di luar alamat.

Panduan autentikasi BPS hanya menjelaskan cara pertama. Cara kedua tertulis di `openapi.yaml`, pada parameter tiap endpoint SDGs.

Contoh dengan `curl`:

```bash
curl "https://webapi.bps.go.id/v1/api/domain/type/all/key/<BPS_API_KEY>"
curl -H "Token: <BPS_API_KEY>" "https://webapi.bps.go.id/v1/sdgs/goals"
```

### Menjaga kunci

- Simpan kunci di variabel lingkungan atau berkas di luar repo. Jangan memasukkannya ke Git.
- Panggil API dari server atau komputer sendiri, bukan dari kode halaman web yang bisa dibaca pengunjung.
- Kunci ikut tertulis di alamat, jadi bisa muncul di log, pesan galat, dan riwayat. Hapus kunci dari teks itu sebelum menyimpannya.
- Bila kunci bocor, ganti di portal.

Di AcuanData, `client.py` mengganti kunci dengan penanda sebelum alamat disimpan atau ditampilkan.

## Bentuk alamat

- Parameter wajib ditulis berpasangan di jalur: `/nama/nilai`.
- Parameter tidak wajib ditulis sebagai kueri: `?nama=nilai&nama=nilai`.
- `/key/<BPS_API_KEY>` selalu paling akhir di jalur, sebelum tanda `?`.

```text
/v1/api/list/model/th/domain/3500/key/<BPS_API_KEY>?var=497&page=1
```

**Kenyataan:** beberapa parameter tidak wajib juga diterima sebagai bagian jalur, misalnya `/var/497` dan `/lang/ind` ([#11](perilaku-nyata.md#n11)). Ini tidak ditulis dokumentasi, jadi jangan menganggapnya berlaku di semua endpoint.

### Pemisah nilai

| Parameter | Satu nilai | Beberapa nilai | Rentang |
|---|---|---|---|
| `th` pada `list/model/data` | `125` | `124;125` | `124:126` |
| `turth` pada `list/model/data` | `61` | `61;62` | `61:63` |
| `kodehs` pada `dataexim` | `09` | `09,18` (dokumentasi menulis `;`) | tidak ada |
| `keyword` | `miskin` | `garis+kemiskinan` | tidak ada |

Paling banyak 3 periode untuk `th` ([#5](perilaku-nyata.md#n5)) dan 20 kode untuk `kodehs` ([#21](perilaku-nyata.md#n21)). Kedua batas ini tidak ditulis dokumentasi. Pemisah pada `turth` hanya bersumber dari dokumentasi dan belum diuji.

### Kode wilayah

| Kode | Panjang | Dipakai oleh | Contoh Jawa Timur |
|---|---|---|---|
| Domain | 4 angka | hampir semua endpoint | `3500` |
| MFD | 7 angka | SIMDASI | `3500000` |
| Id wilayah sensus | angka, berbeda per sensus | `sensus/id/41` | `98822` (`st2023`), `91637` (`sp2010`) |
| Id baris (`vervar`) | angka, ditentukan tiap tabel | `list/model/data` | `3500` pada tabel pusat |

Jangan menebak satu kode dari kode lain. Ambil dari daftar yang sesuai.

## Halaman

Halaman berarti daftar panjang dibagi menjadi beberapa jawaban.

### Info halaman

Pada endpoint daftar, unsur pertama `data` berisi info halaman dan unsur kedua berisi itemnya.

| Field | Arti |
|---|---|
| `page` | Halaman saat ini |
| `pages` | Jumlah halaman |
| `per_page` | Item per halaman |
| `count` | Item di halaman ini |
| `total` | Jumlah semua item |

Untuk membaca semuanya, minta halaman 1 sampai `pages`, lalu gabungkan unsur kedua.

### Parameter halaman menurut endpoint

| Parameter | Endpoint yang menuliskannya |
|---|---|
| `page` | Hampir semua `list`, dan pencarian (wajib) |
| `perpage` | `tablestatistic`, `glosarium` (paling banyak 500), klasifikasi, pencarian |
| `limit` | `port`, `country`, `hs-code` |
| `nopage=1` | `turvar` saja; semua item dalam satu jawaban |
| `page[number]`, `page[size]` | `/v1/sdgs/datasets` saja |

### Kenyataan

- Ukuran bawaan pada contoh adalah 10 item per halaman.
- `perpage` diabaikan tanpa pesan pada daftar variabel ([#7](perilaku-nyata.md#n7)).
- `hs-code` memberi paling banyak 100 item per halaman, walau `per_page` menulis angka yang lebih besar ([#26](perilaku-nyata.md#n26)).
- `page[number]` pada layanan SDGs mulai dari 0, bukan 1 ([#42](perilaku-nyata.md#n42)).
- `subjectcsa`, `list/model/sdgs`, dan `list/model/sdds` berhalaman walau `page` tidak ditulis ([#12](perilaku-nyata.md#n12), [#45](perilaku-nyata.md#n45)).
- Info halaman pada sensus dan SIMDASI selalu 1 dari 1 dan tidak bisa dipakai ([#34](perilaku-nyata.md#n34)).
- Data ekspor-impor dan isi data SDGs tidak berhalaman. Semua baris datang sekaligus.

## Batas permintaan

BPS mengirim sisa jatah lewat header jawaban.

| Header | Arti |
|---|---|
| `Ratelimit-Limit` | Jatah permintaan yang berlaku |
| `Ratelimit-Remaining` | Sisa jatah |
| `Ratelimit-Policy` | Daftar aturan. `q` adalah jatah dan `w` adalah lama jendela dalam detik |

Contoh di dokumentasi memuat tiga aturan: `sustained` (60 detik), `hourly` (3.600 detik), dan `daily` (86.400 detik). Jatah pada ketiganya 9999999. Angka itu contoh, bukan batas yang bisa diandalkan.

Dokumentasi meminta aplikasi membaca header ini, tidak menganggap jatahnya tetap, dan menunggu sebelum mencoba lagi setelah ditolak. Dokumentasi tidak menyebut kode HTTP untuk penolakan dan tidak menyebut header `Retry-After`.

**Kenyataan:** pada 23 Desember 2026 header menyebut 60 permintaan per menit, 1.000 per jam, dan 10.000 per hari untuk satu kunci. Setelah batas menit terlewati, jawabannya HTTP 429 dengan `Retry-After: 60` ([#47](perilaku-nyata.md#n47)).

Yang dilakukan `client.py`:

- mengirim paling banyak 50 permintaan per menit;
- melambat bila `Ratelimit-Remaining` di bawah 5;
- mencoba paling banyak 3 kali untuk HTTP 429, 500, 502, 503, dan 504;
- mengikuti `Retry-After` bila ada, dan berhenti dengan pesan jelas bila waktunya lebih dari 30 detik.

## Galat

### Menurut dokumentasi

Untuk hal yang tidak ada, isi jawabannya `status` = `Error`, `data-availability` = `not-available`, dan daftar kosong. Dokumentasi menyarankan memeriksa isi jawaban, tidak hanya kode HTTP. Penyebab yang disebut:

| Gejala | Yang diperiksa |
|---|---|
| `not-available` dengan daftar kosong | Domain, variabel, periode, atau id tidak ada. Cari lewat endpoint daftar yang sesuai. |
| Kosong padahal id benar | Mungkin tidak ada data untuk periode atau saringan itu. |
| Jawaban aneh atau ditolak | Periksa bagian `/key/` lebih dulu. |
| Indikator strategis kosong | Hanya domain `0000` dan provinsi yang didukung. |

### Kenyataan

Contoh kode di dokumentasi, yang hanya memeriksa `status` dan `data-availability`, tidak cukup. Variabel yang tidak ada dan tabel SIMDASI yang tidak ada tetap dijawab `OK` dan `available`.

Periksa berurutan:

1. **Bukan JSON, atau larik JSON berisi teks HTML.** Anggap gagal, walau HTTP 200.
2. **Kode HTTP 400 ke atas.** Anggap gagal, lalu baca pesannya.
3. **Ada `errors`.** Baca `errors[0].detail`.
4. **`status` bernilai `error`**, tanpa membedakan huruf besar dan kecil. Baca `message`.
5. **`status` atau `data-availability` bernilai `list-not-available`.** Tidak ada data. `data` bisa berupa larik kosong, teks kosong, atau `null`.
6. **SIMDASI dan sensus:** periksa juga `status` di `data[1]`.
7. **Data dinamis:** `var` kosong berarti variabel tidak ada. `tahun` atau `datacontent` kosong berarti tidak ada data untuk pilihan itu.

Contoh tiap bentuk ada di [#1](perilaku-nyata.md#n1) sampai [#4](perilaku-nyata.md#n4) dan [#36](perilaku-nyata.md#n36). Bentuk jawaban untuk kunci yang salah tidak punya contoh tersimpan.

## Simpanan (cache)

Simpanan berarti menyimpan jawaban sebentar supaya permintaan yang sama tidak dikirim berulang. Dokumentasi menganjurkannya untuk data yang jarang berubah, misalnya daftar domain. Lama simpan disesuaikan dengan seberapa sering datanya diperbarui. Kunci dan rahasia lain tidak boleh ikut disimpan. Dokumentasi tidak memberi angka lama simpan.

Lama simpan di AcuanData:

| Isi | Lama |
|---|---|
| Hasil pencarian, daftar dan rincian dokumen, isi tabel dinamis, statis, SIMDASI, SDGs, dan ekspor-impor | 1 jam |
| Daftar subjek, tabel, periode, kegiatan sensus, pelabuhan, negara, dan kumpulan data SDGs; pencarian kode HS; isi data sensus | 1 hari |
| Daftar domain, wilayah sensus, dan kode HS untuk ekspor-impor | 7 hari |

Alamat yang disimpan memakai penanda, bukan kunci asli.

## Bahasa

- `lang` menerima `ind` (Indonesia, bawaan) dan `eng` (Inggris).
- Pada `list` dan pencarian, `lang` adalah kueri. Pada `view`, `lang` adalah bagian jalur dan wajib.
- Beberapa layanan tidak punya `lang` dan mengirim dua bahasa sekaligus dalam field berakhiran `_en`: glosarium dan SIMDASI. Klasifikasi memakai pasangan `judul` dan `title`.
- Ekspor-impor, sensus, dan layanan SDGs tidak menuliskan pilihan bahasa.
- Kata kunci tampaknya dicocokkan dengan judul dalam bahasa yang diminta ([#8](perilaku-nyata.md#n8)).

## Angka dan teks

Dokumentasi tidak membahas hal ini. Semuanya teramati pada jawaban asli.

| Layanan | Bentuk angka |
|---|---|
| Data dinamis | Bilangan JSON, misalnya `26.47` |
| Ekspor-impor | Bilangan JSON |
| SIMDASI | Teks dengan ejaan Indonesia, misalnya `"1.127,57"` |
| Layanan SDGs | Teks dengan titik desimal |
| Tabel statis | HTML dari Excel |

- Label, judul, dan catatan bisa memuat HTML atau HTML yang sudah diubah menjadi `&lt;p&gt;`. Bersihkan sebelum ditampilkan.
- Zona waktu tidak seragam. SIMDASI memakai WIB. Layanan SDGs memakai UTC. Ekspor-impor menulis UTC dengan label WIB ([#24](perilaku-nyata.md#n24)).

## Pembaruan platform

BPS memindahkan layanan ini ke server baru. Yang berubah menurut dokumentasi:

- Portal pengembang memakai SSO (*Single Sign-On*, satu akun untuk banyak layanan).
- Pemilik akun lama masuk dengan **alamat email yang sama**. Kunci lama tetap terhubung ke email itu.
- Pengguna baru mendaftar lewat portal.
- Header batas permintaan ditambahkan.
- Pemakaian simpanan dianjurkan.

Langkah pindah bagi pengguna lama:

1. Masuk atau daftar ulang dengan email akun lama.
2. Pastikan kunci lama terlihat di akun itu.
3. Sesuaikan aplikasi dengan header batas permintaan.
4. Pertimbangkan simpanan untuk permintaan yang berulang.

Dokumentasi tidak menulis tanggal perpindahan dan tidak menyebut kapan server lama dimatikan. Ketentuan penggunaan dicatat terpisah di [ketentuan.md](ketentuan.md).

## Catatan perubahan

Hanya ada satu versi, **1.0.0**, tanpa tanggal:

- pindah ke server baru;
- dokumentasi baru dengan alat uji permintaan;
- semua layanan yang didokumentasikan tercakup;
- katalog id variabel SDGs dan SDDS ditambahkan.

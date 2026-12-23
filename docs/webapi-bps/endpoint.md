# Daftar endpoint WebAPI BPS

Berkas ini memuat **59 dari 59 endpoint** yang tertulis di `openapi.yaml` versi 1.0.0 (dibaca 23 Desember 2026).
Semua endpoint memakai metode `GET` dan berada di `https://webapi.bps.go.id`.

Endpoint adalah satu alamat layanan yang bisa diminta. Cara menghitung ulang jumlahnya ada di [README](README.md#mengulang-pemeriksaan).

## Cara membaca berkas ini

- **Jalur** berarti nilai ditulis di dalam alamat, di tempat `{nama}`. Semua parameter jalur wajib diisi.
- **Kueri** berarti nilai ditulis setelah tanda `?`. Kueri tidak wajib, kecuali ditulis "wajib".
- **Respons** menyebut bentuk jawaban (A sampai F, lihat di bawah) dan nama field pada tiap item.
- **AcuanData** menyebut apakah kode kita memakai endpoint itu, dan di modul mana. Modul ada di `plugins/acuandata/skills/riset-bps/scripts/bps_core/`.
- **#5** dan sejenisnya menunjuk nomor di [perilaku-nyata.md](perilaku-nyata.md), yaitu perbedaan antara dokumentasi dan kenyataan.
- "Teramati" berarti field itu ada pada jawaban asli tetapi tidak ditulis dokumentasi.

### Parameter yang sering muncul

| Nama | Letak | Nilai yang boleh | Arti |
|---|---|---|---|
| `key` | jalur, wajib | teks | Kunci API. Selalu menjadi bagian terakhir alamat. |
| `Token` | header, wajib | teks | Kunci API untuk layanan `/v1/sdgs`. Tidak ada `key` di alamat. |
| `domain` | jalur, wajib | 4 angka, misalnya `0000` | Kode kantor BPS. `0000` adalah pusat. Ambil dari endpoint 1. |
| `lang` | kueri | `ind` (bawaan), `eng` | Bahasa jawaban. |
| `lang` | jalur, wajib pada endpoint `view` | `ind`, `eng` | Bahasa jawaban. |
| `page` | kueri | bilangan bulat mulai 1 | Nomor halaman. |
| `perpage` | kueri | bilangan bulat mulai 1 | Jumlah item per halaman. Hanya sebagian endpoint. |
| `limit` | kueri | bilangan bulat mulai 1 | Jumlah item per halaman pada daftar acuan ekspor-impor. |
| `month` | kueri | 1 sampai 12 | Bulan. |
| `year` | kueri | tahun 4 angka | Tahun. |
| `keyword` | kueri | teks, antarkata memakai `+` | Kata pencarian. |
| `wilayah`, `parent` | jalur, wajib | 7 angka | Kode wilayah MFD (Master File Desa, daftar kode wilayah BPS), misalnya `5300000`. |

### Bentuk respons

| Bentuk | Dipakai oleh | Isi |
|---|---|---|
| **A**, daftar | hampir semua `list` | `status`, `data-availability`, lalu `data` berisi dua hal: info halaman dan larik item. Info halaman: `page`, `pages`, `per_page`, `count`, `total`. |
| **B**, rincian | hampir semua `view` | `status`, `data-availability`, dan `data` berupa satu objek. |
| **C**, data dinamis | endpoint 10 | Tidak ada `data`. Label dan angka ada di tingkat teratas: `var`, `turvar`, `labelvervar`, `vervar`, `tahun`, `turtahun`, `datacontent`. |
| **D**, bertingkat | isi sensus dan semua SIMDASI | `data` berisi info halaman dan satu objek. Objek itu punya `status` sendiri dan `data` sendiri. |
| **E**, ekspor-impor | endpoint 32 | `status`, `data-availability`, `metadata`, dan `data` berupa larik baris. Tidak ada info halaman. |
| **F**, layanan SDGs | semua `/v1/sdgs` | `meta`, `jsonapi`, dan `data`. Teramati juga `links`. Tidak ada `status` di tingkat teratas. |

Dokumentasi menulis tiga hasil untuk endpoint `/v1/api` dan pencarian: `200` (berhasil), `404` (tidak ada), dan hasil lain (gagal).
Daftar acuan ekspor-impor (33 sampai 36) hanya menulis `200` dan hasil lain. Layanan SDGs hanya menulis `200`.
Kenyataannya lebih beragam. Lihat [aturan-umum.md](aturan-umum.md#galat).

## Ringkasan

"Contoh" berarti ada jawaban asli yang tersimpan dari pengujian 23 Desember 2026. "Galat" berarti yang tersimpan hanya pesan gagal.

| No | Kelompok | Endpoint | AcuanData | Contoh |
|---|---|---|---|---|
| 1 | Domain | `domain/type` | ya | ada (`all`) |
| 2 | Subjek | `list/model/subject` | tidak | ada |
| 3 | Subjek | `list/model/subcat` | tidak | ada |
| 4 | Subjek | `list/model/subcatcsa` | tidak | ada |
| 5 | Subjek | `list/model/subjectcsa` | ya | ada |
| 6 | Data dinamis | `list/model/var` | tidak | ada |
| 7 | Data dinamis | `list/model/vervar` | tidak | ada |
| 8 | Data dinamis | `list/model/turvar` | tidak | ada |
| 9 | Data dinamis | `list/model/th` | ya | ada |
| 10 | Data dinamis | `list/model/data` | ya | ada |
| 11 | Data dinamis | `list/model/turth` | tidak | ada |
| 12 | Data dinamis | `list/model/unit` | tidak | ada |
| 13 | Tabel statis | `list/model/statictable` | tidak | ada |
| 14 | Tabel statis | `view` … `statictable` | ya | ada |
| 15 | Tabel menurut CSA | `list/model/tablestatistic` | ya | ada |
| 16 | Tabel menurut CSA | `view` … `tablestatistic` | tidak | ada |
| 17 | Siaran pers | `list/model/pressrelease` | ya | ada |
| 18 | Siaran pers | `view` … `pressrelease` | ya | ada |
| 19 | Publikasi | `list/model/publication` | ya | ada |
| 20 | Publikasi | `view` … `publication` | ya | ada |
| 21 | Indikator strategis | `list/model/indicators` | ya | ada |
| 22 | Infografis | `list/model/infographic` | ya | ada |
| 23 | Berita | `list/model/news` | ya | ada |
| 24 | Berita | `view` … `news` | ya | ada |
| 25 | Berita | `list/model/newscategory` | tidak | ada |
| 26 | Glosarium | `list/model/glosarium` | tidak | galat |
| 27 | Glosarium | `view/model/glosarium` | tidak | galat |
| 28 | SDGs dan SDDS | `list/model/sdgs` | tidak | ada |
| 29 | SDGs dan SDDS | `list/model/sdds` | tidak | ada |
| 30 | Klasifikasi | `list/model/{model}` | tidak | galat |
| 31 | Klasifikasi | `view/model/{model}` | tidak | galat |
| 32 | Ekspor-impor | `dataexim` | ya | ada |
| 33 | Ekspor-impor | `list/model/year-exim-data` | ya | ada |
| 34 | Ekspor-impor | `list/model/port` | ya | ada |
| 35 | Ekspor-impor | `list/model/country` | ya | ada |
| 36 | Ekspor-impor | `list/model/hs-code` | ya | ada |
| 37 | Sensus | `sensus/id/37` | ya | ada |
| 38 | Sensus | `sensus/id/38` | ya | ada |
| 39 | Sensus | `sensus/id/39` | ya | ada |
| 40 | Sensus | `sensus/id/40` | ya | ada |
| 41 | Sensus | `sensus/id/41` | ya | ada |
| 42 | SIMDASI | `simdasi/id/26` | tidak | ada |
| 43 | SIMDASI | `simdasi/id/27` | tidak | ada |
| 44 | SIMDASI | `simdasi/id/28` | tidak | ada |
| 45 | SIMDASI | `simdasi/id/22` | tidak | ada |
| 46 | SIMDASI | `simdasi/id/34` | tidak | ada |
| 47 | SIMDASI | `simdasi/id/36` | tidak | ada |
| 48 | SIMDASI | `simdasi/id/23` | ya | ada |
| 49 | SIMDASI | `simdasi/id/24` | tidak | ada |
| 50 | SIMDASI | `simdasi/id/25` | ya | ada |
| 51 | Pencarian | `searching/content` | ya | ada |
| 52 | Akses SDGs | `/v1/sdgs` | tidak | ada |
| 53 | Akses SDGs | `/v1/sdgs/goals` | ya | ada |
| 54 | Akses SDGs | `/v1/sdgs/goals/{id}` | tidak | ada |
| 55 | Akses SDGs | `/v1/sdgs/indicators` | tidak | ada |
| 56 | Akses SDGs | `/v1/sdgs/indicators/{id}` | tidak | ada |
| 57 | Akses SDGs | `/v1/sdgs/datasets` | ya | ada |
| 58 | Akses SDGs | `/v1/sdgs/datasets/{id}` | tidak | ada |
| 59 | Akses SDGs | `/v1/sdgs/datasets/{id}/{relationships}` | ya (`catalogue`) | ada |

AcuanData memakai 27 endpoint. Sebanyak 11 endpoint belum punya contoh jawaban, sehingga uraiannya hanya bersumber dari dokumentasi.

---

## Jangkauan AcuanData

Diperiksa 23 Desember 2026. Semua 59 endpoint sudah dicoba langsung. Endpoint yang bertanda "tidak" tidak membuat data
apa pun terlewat, kecuali dua layanan yang memang mati di sisi BPS.

| Endpoint | Mengapa tidak dipakai | Pemeriksaan |
|---|---|---|
| 2, 3, 4 | Pengelompokan subjek lama dan kategori besarnya. Endpoint 5 memberi subjek yang dipakai tabel sekarang. | Jawaban contohnya dibaca |
| 6, 13 | Endpoint 15 memuat tabel dinamis, statis, dan buku tahunan sekaligus. | Jumlahnya dibandingkan di 8 kantor (`0000`, `1100`, `3171`, `3500`, `3573`, `3578`, `5300`, `9400`). Tabel statis sama persis. Tabel dinamis sama di 4 kantor, dan berbeda 1, 1, 5, dan 6 di empat kantor lain. Satu yang diperiksa (`1100`, variabel 852) tidak punya data sama sekali. |
| 7, 8, 11, 12 | Label baris, kategori, periode, dan satuan sudah ikut di endpoint 10. | Jawaban contohnya dibaca |
| 16 | Sama dengan endpoint 10, 14, dan 50 yang sudah dipakai. | Jawaban contohnya dibaca |
| 25 | Hanya dua kategori berita. | Dicoba |
| 26, 27, 30, 31 | **Tidak terjangkau.** Glosarium, KBLI, dan KBKI dijawab BPS dengan galat ([#46](perilaku-nyata.md#n46)). | Kedua daftar dicoba tiga kali pada waktu berbeda, rinciannya sekali |
| 28, 29 | Tabelnya juga ada di endpoint 15. | Semua 63 id SDDS ada. Dari 248 id SDGs, 246 ada; dua sisanya (351 dan 1821) tidak punya data |
| 42 sampai 47, 49 | Daftar wilayah dan tabel buku tahunan sudah lengkap di endpoint 48 (`simdasi/id/23`) dan daftar kantor. | Jawaban contohnya dibaca |
| 52, 54, 55, 56, 58 | Rincian satu entri dari daftar yang sudah dipakai. | Dicoba |

Yang tidak ada di WebAPI sama sekali: data mikro survei (Susenas, Sakernas, dan lainnya), isi berkas PDF publikasi, dan
gambar infografis sebagai data.

## Domain

Domain adalah situs satu kantor BPS: pusat, provinsi, kabupaten, atau kota.

### 1. `GET /v1/api/domain/type/{type}/key/{key}`

- **Guna:** daftar kantor BPS beserta kode dan alamat situsnya. Kode ini dipakai hampir semua endpoint lain.
- **Jalur:** `type` = `all` (semua), `prov` (provinsi), `kab` (kabupaten dan kota), atau `kabbyprov` (kabupaten dan kota dalam satu provinsi); `key`.
- **Kueri:** `prov` = kode provinsi 4 angka, misalnya `1100`. Wajib bila `type` adalah `kabbyprov`. Diabaikan pada nilai lain.
- **Respons:** A. Item: `domain_id`, `domain_name`, `domain_url`. Info halaman hanya berisi `page`, `pages`, `total`.
- **AcuanData:** ya, `regions.py` (`all_regions`) dengan `type` = `all`.
- **Catatan:** `all` mengembalikan 549 kantor dalam satu halaman. Nama tidak memuat kata "Kabupaten" atau "Kota", sehingga 28 nama dipakai dua kantor (misalnya `Solok` untuk `1303` dan `1372`). Empat provinsi baru di Papua tidak ada di daftar ini, lihat #39. Nilai `prov`, `kab`, dan `kabbyprov` belum diuji.

## Subjek

Subjek adalah topik yang mengelompokkan variabel dan tabel. Ada dua susunan: subjek lama, dan subjek CSA (*Classification of Statistical Activities*, penggolongan kegiatan statistik).

### 2. `GET /v1/api/list/model/subject/domain/{domain}/key/{key}`

- **Guna:** daftar subjek lama di satu domain.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `subcat` = id kategori dari endpoint 3 (bilangan bulat); `page`.
- **Respons:** A. Item: `sub_id`, `title`, `subcat_id`, `subcat`, `ntabel` (jumlah tabel, boleh `null`).
- **AcuanData:** tidak.
- **Catatan:** pada contoh tersimpan semua `ntabel` bernilai `null`.

### 3. `GET /v1/api/list/model/subcat/domain/{domain}/key/{key}`

- **Guna:** daftar kategori besar yang menaungi subjek lama.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `page`.
- **Respons:** A. Item: `subcat_id`, `title`.
- **AcuanData:** tidak.

### 4. `GET /v1/api/list/model/subcatcsa/domain/{domain}/key/{key}`

- **Guna:** daftar kategori besar untuk subjek CSA.
- **Jalur:** `domain`, `key`.
- **Kueri:** tidak ada yang ditulis.
- **Respons:** A. Item: `subcat_id`, `title`.
- **AcuanData:** tidak.
- **Catatan:** teramati tiga kategori: `514` Statistik Demografi dan Sosial, `515` Statistik Ekonomi, `516` Statistik Lingkungan Hidup dan Multi-domain.

### 5. `GET /v1/api/list/model/subjectcsa/domain/{domain}/key/{key}`

- **Guna:** daftar subjek CSA.
- **Jalur:** `domain`, `key`.
- **Kueri:** `subcat` = id kategori CSA dari endpoint 4 (bilangan bulat). Dokumentasi tidak menulis `page`, padahal jawabannya berhalaman, lihat #12.
- **Respons:** A. Item: `sub_id`, `title`, `subcat_id`, `subcat`, `ntabel`. Teramati: `desc`.
- **AcuanData:** ya, `catalog.py` (`browse`, topik `subjects`).

## Data dinamis

Data dinamis adalah tabel yang disusun dari potongan: variabel (apa yang diukur), variabel vertikal (baris, misalnya provinsi), variabel turunan (kolom atau rincian), tahun, dan periode di dalam tahun.

### 6. `GET /v1/api/list/model/var/domain/{domain}/key/{key}`

- **Guna:** daftar variabel, yaitu tabel dinamis, di satu domain.
- **Jalur:** `domain`, `key`.
- **Kueri:**
  - `lang` (`ind`, `eng`)
  - `subject` = id subjek lama dari endpoint 2 (bilangan bulat)
  - `page`
  - `year` = hanya variabel yang punya data tahun itu
  - `area` = `0` atau `1`; `1` berarti hanya variabel yang ada di domain itu
  - `vervar` = id variabel vertikal (bilangan bulat)
- **Respons:** A. Item: `var_id`, `title`, `sub_id`, `sub_name`, `def`, `notes`, `vertical`, `unit` (boleh `null`), `graph_id`, `graph_name`. Teramati: `subcsa_id`, `subcsa_name`.
- **AcuanData:** tidak. Kita mencari tabel lewat endpoint 51.
- **Catatan:** `perpage` diabaikan (#7). `keyword` berfungsi walau tidak ditulis (#8).

### 7. `GET /v1/api/list/model/vervar/domain/{domain}/key/{key}`

- **Guna:** daftar baris sebuah variabel, misalnya daftar provinsi.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `var` = id variabel (bilangan bulat); `page`.
- **Respons:** A. Item menurut dokumentasi: `vervar_id`, `vervar`, `item_ver_id`, `group_ver_id`, `name_group_ver_id`. Kenyataannya id ada di `kode_ver_id`, lihat #9.
- **AcuanData:** tidak. Daftar baris sudah ikut dalam jawaban endpoint 10.

### 8. `GET /v1/api/list/model/turvar/domain/{domain}/key/{key}`

- **Guna:** daftar rincian (variabel turunan) sebuah variabel, misalnya perkotaan dan perdesaan.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `var` = id variabel; `group` = id kelompok variabel vertikal; `nopage` = `0` atau `1` (`1` berarti semua item dalam satu jawaban); `page`.
- **Respons:** A. Item: `turvar_id`, `turvar`, `group_turvar_id`, `name_group_turvar`. Teramati: `var_id`, `var_name`.
- **AcuanData:** tidak.

### 9. `GET /v1/api/list/model/th/domain/{domain}/key/{key}`

- **Guna:** daftar periode (biasanya tahun) yang tersedia untuk sebuah variabel.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `var` = id variabel; `page`.
- **Respons:** A. Item: `th_id`, `th`. Teramati: `var_id`, `var_name`.
- **AcuanData:** ya, `dynamic.py` (`available`). Kita menulis `var` di jalur, `…/domain/{domain}/var/{var}/key/{key}`, dan bentuk itu diterima (#11).
- **Catatan:** pada semua contoh, `th_id` sama dengan tahun dikurangi 1900 (`126` untuk 2026). Ini pola yang teramati, bukan aturan tertulis. Tetap ambil id dari endpoint ini.

### 10. `GET /v1/api/list/model/data/domain/{domain}/var/{var}/th/{th}/key/{key}`

- **Guna:** angka satu variabel beserta label untuk membacanya.
- **Jalur:** `domain`; `var` = id variabel (bilangan bulat); `th` = satu id periode (`125`), daftar (`124;125`), atau rentang (`124:126`); `key`. Paling banyak 3 periode per permintaan, lihat #5.
- **Kueri:**
  - `lang` (`ind`, `eng`)
  - `turvar` = id variabel turunan (bilangan bulat)
  - `vervar` = id variabel vertikal (bilangan bulat)
  - `turth` = id periode turunan; satu id, daftar dengan `;`, atau rentang dengan `:`
- **Respons:** C.
  - `var`: larik berisi `val`, `label`, `unit`, `subj`, `def`, `decimal`, `note`
  - `turvar`, `vervar`, `tahun`, `turtahun`: larik berisi `val` dan `label`
  - `labelvervar`: nama variabel vertikal
  - `metadata`: ditulis dokumentasi, tidak ada pada contoh dari endpoint ini
  - `datacontent`: objek berisi kode dan angka
  - Teramati: `last_update`, `subject`, `related`
- **Kode pada `datacontent`:** gabungan id tanpa pemisah, dengan urutan `vervar` + `var` + `turvar` + `tahun` + `turtahun`. Contoh `350019243412561` adalah `3500` + `192` + `434` + `125` + `61`. Karena tidak ada pemisah, jangan memotong kode. Susun semua kode yang mungkin dari label, lalu cocokkan.
- **AcuanData:** ya, `dynamic.py` (`_fetch`). Kita menulis `lang` di jalur (#11).
- **Catatan:** variabel atau periode yang salah tetap dijawab `OK` (#3, #4). Label bisa memuat HTML, misalnya `<b>ACEH</b>`.

### 11. `GET /v1/api/list/model/turth/domain/{domain}/key/{key}`

- **Guna:** daftar periode di dalam tahun, misalnya bulan, triwulan, atau semester.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `var` = id variabel; `page`.
- **Respons:** A. Item: `turth_id`, `turth`, `group_turth_id`, `name_group_turth`. Teramati: `var_id`, `var_name`.
- **AcuanData:** tidak. Daftar periode sudah ikut dalam jawaban endpoint 10.

### 12. `GET /v1/api/list/model/unit/domain/{domain}/key/{key}`

- **Guna:** daftar satuan ukuran di satu domain.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `page`.
- **Respons:** A. Item: `unit_id`, `unit`.
- **AcuanData:** tidak.
- **Catatan:** teramati 89 satuan di kantor pusat. Satuan `0` berbunyi "Tidak Ada Satuan".

## Tabel statis

Tabel statis adalah lembar Excel yang diterbitkan sebagai HTML.

### 13. `GET /v1/api/list/model/statictable/domain/{domain}/key/{key}`

- **Guna:** daftar tabel statis di satu domain.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `page`; `month` (1 sampai 12); `year`; `keyword`.
- **Respons:** A. Item: `table_id`, `title`, `subj_id`, `subj`, `updt_date`, `size`, `excel` (tautan unduh, boleh `null`).
- **AcuanData:** tidak.

### 14. `GET /v1/api/view/domain/{domain}/model/statictable/lang/{lang}/id/{id}/key/{key}`

- **Guna:** isi satu tabel statis.
- **Jalur:** `domain`; `lang` (`ind`, `eng`); `id` = id tabel dari endpoint 13 (bilangan bulat); `key`.
- **Kueri:** tidak ada.
- **Respons:** B. Field menurut dokumentasi: `table_id`, `subj_id`, `title`, `table` (HTML), `cr_date`, `updt_date`, `size`, `excel`. Kenyataannya nama field subjek berbeda, lihat #15.
- **AcuanData:** ya, `static.py` (`_fetch`).
- **Catatan:** id yang salah dijawab HTTP 200 dengan `data` kosong (#2).

## Tabel menurut subjek CSA

Kelompok ini menyatukan tiga jenis tabel. Jenisnya ditulis di `tablesource`: `1` tabel statis, `2` tabel dinamis, `3` tabel SIMDASI (Daerah Dalam Angka).

### 15. `GET /v1/api/list/model/tablestatistic/domain/{domain}/key/{key}`

- **Guna:** daftar semua jenis tabel menurut subjek CSA.
- **Jalur:** `domain`, `key`.
- **Kueri:** `subject` = id subjek CSA dari endpoint 5 (bilangan bulat); `page`; `perpage`.
- **Respons:** A. Item menurut dokumentasi: `id`, `title`, `id_subject`, `subject`, `id_subcat`, `subcat`, `tablesource`. Kenyataannya sedikit berbeda, lihat #13.
- **AcuanData:** ya, `catalog.py` (`_subject_tables`).
- **Catatan:** `id` adalah teks base64 dari `nomor#sumber` atau, untuk SIMDASI, `nomor#3#wilayah`. Contoh `NTkjMg==` adalah `59#2`.

### 16. `GET /v1/api/view/domain/{domain}/model/tablestatistic/id/{id}/lang/{lang}/key/{key}`

- **Guna:** isi satu tabel dari endpoint 15.
- **Jalur:** `domain`; `id` = id tabel dari endpoint 15 (teks); `lang` (`ind`, `eng`); `key`.
- **Kueri:** `year` = tahun 4 angka di antara periode tertua dan terbaru tabel itu.
- **Respons:** dokumentasi menyebut isinya bergantung pada jenis tabel. Teramati: tabel statis memakai bentuk B, tabel dinamis memakai bentuk C, tabel SIMDASI memakai bentuk D dengan isi seperti endpoint 50. Tabel statis dan dinamis mendapat tambahan `related` dan `metadata`.
- **AcuanData:** tidak. Kita memakai endpoint 10, 14, dan 50.
- **Catatan:** tabel SIMDASI tampaknya butuh `year` (#14).

## Siaran pers

BPS menyebutnya Berita Resmi Statistik (BRS).

### 17. `GET /v1/api/list/model/pressrelease/domain/{domain}/key/{key}`

- **Guna:** daftar siaran pers di satu domain.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `page`; `month` (1 sampai 12); `year`; `keyword`.
- **Respons:** A. Item: `brs_id`, `title`, `rl_date` (tanggal rilis), `updt_date`, `pdf`, `size`. Teramati: `domain`, `subcsa_id`, `subcsa`, `subj_id`, `subj`, `series`, `series_id`, `abstract`, `slide`, `thumbnail`.
- **AcuanData:** ya, `catalog.py` (`_documents`).
- **Catatan:** `brs_id` berupa angka (#18). Pada contoh, `size` di daftar bernilai `-`; ukuran sebenarnya ada di rincian.

### 18. `GET /v1/api/view/domain/{domain}/model/pressrelease/lang/{lang}/id/{id}/key/{key}`

- **Guna:** satu siaran pers beserta abstraknya.
- **Jalur:** `domain`; `lang` (`ind`, `eng`); `id` = `brs_id` dari endpoint 17; `key`.
- **Kueri:** tidak ada.
- **Respons:** B. Field: sama dengan endpoint 17, ditambah `abstract`. Teramati: `infographics`, `related`.
- **AcuanData:** ya, `documents.py` (`get`).
- **Catatan:** id yang salah dijawab HTTP 404 (#2).

## Publikasi

### 19. `GET /v1/api/list/model/publication/domain/{domain}/key/{key}`

- **Guna:** daftar publikasi di satu domain.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `page`; `month` (1 sampai 12); `year`; `keyword`.
- **Respons:** A. Item: `pub_id`, `title`, `issn`, `sch_date` (tanggal terjadwal), `rl_date` (tanggal rilis), `updt_date`, `cover`, `pdf`, `size`. Teramati: `kat_no`, `abstract`, `id_subject_csa`, `subject_csa`.
- **AcuanData:** ya, `catalog.py` (`_documents`).

### 20. `GET /v1/api/view/domain/{domain}/model/publication/lang/{lang}/id/{id}/key/{key}`

- **Guna:** satu publikasi beserta nomor katalog dan abstrak.
- **Jalur:** `domain`; `lang` (`ind`, `eng`); `id` = `pub_id` dari endpoint 19; `key`.
- **Kueri:** tidak ada.
- **Respons:** B. Field: sama dengan endpoint 19, ditambah `kat_no` (nomor katalog), `pub_no` (nomor publikasi), `abstract`. Teramati: `id_subject_csa`, `subject_csa`, `periode`, `bahasa`, `revisi`, `related`.
- **AcuanData:** ya, `documents.py` (`get`).

## Indikator strategis

### 21. `GET /v1/api/list/model/indicators/domain/{domain}/key/{key}`

- **Guna:** angka utama terbaru, misalnya inflasi dan kemiskinan.
- **Jalur:** `domain`, `key`. Hanya domain pusat (`0000`) dan provinsi yang didukung.
- **Kueri:** `lang` (`ind`, `eng`); `var` = id variabel (bilangan bulat); `page`.
- **Respons:** A. Item menurut dokumentasi: `title`, `desc`, `data_source`, `value`, `unit`. Kenyataannya tidak ada `desc`, lihat #19.
- **AcuanData:** ya, `catalog.py` (`_indicators`).
- **Catatan:** kalimat pada item bisa bertentangan dengan angkanya (#20). Pakai `value` dan `periode`, lalu cocokkan dengan endpoint 10.

## Infografis

### 22. `GET /v1/api/list/model/infographic/domain/{domain}/key/{key}`

- **Guna:** daftar infografis di satu domain.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `page`; `keyword`.
- **Respons:** A. Item: `inf_id`, `title`, `img`, `desc`, `category` (nomor tema, misalnya `1` sosial dan kependudukan, `2` ekonomi dan perdagangan), `dl` (tautan unduh).
- **AcuanData:** ya, `catalog.py` (`_infographics`).
- **Catatan:** diuji 23 Desember 2026. Ada juga `date`, yang kadang kosong. Halaman publiknya `{situs}/id/infographic?id={inf_id}`.

## Berita

### 23. `GET /v1/api/list/model/news/domain/{domain}/key/{key}`

- **Guna:** daftar berita kegiatan BPS.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`); `page`; `newscat` = `sensus`, `survey`, atau `lainnya`; `month` (1 sampai 12); `year`; `keyword`.
- **Respons:** A. Item: `news_id`, `newscat_id`, `newscat_name`, `title`, `news`, `rl_date`, `picture`. Teramati: `tags`, `hit`.
- **AcuanData:** ya, `catalog.py` (`_documents`), untuk menelusuri berita satu kantor. Pencarian kata memakai endpoint 51.
- **Catatan:** walau bernama id, `newscat_id` berisi teks, misalnya `Siaran Pers`.

### 24. `GET /v1/api/view/domain/{domain}/model/news/lang/{lang}/id/{id}/key/{key}`

- **Guna:** satu berita dengan teks lengkap.
- **Jalur:** `domain`; `lang` (`ind`, `eng`); `id` = `news_id` dari endpoint 23 (bilangan bulat); `key`.
- **Kueri:** tidak ada.
- **Respons:** B. Field: `news_id`, `newscat_id`, `newscat_name`, `title`, `news`, `rl_date`, `picture`. Teramati: `tags`, `related`, dan `news_type` sebagai ganti `newscat_id` (#17).
- **AcuanData:** ya, `documents.py` (`get`).

### 25. `GET /v1/api/list/model/newscategory/domain/{domain}/key/{key}`

- **Guna:** daftar kategori berita.
- **Jalur:** `domain`, `key`.
- **Kueri:** `lang` (`ind`, `eng`).
- **Respons:** A. Item: `newscat_id`, `newscat_name`.
- **AcuanData:** tidak.
- **Catatan:** teramati dua kategori. Isi `newscat_id` berupa teks, misalnya `Sensus dan Survey`.

## Glosarium

Glosarium memuat istilah statistik dan definisinya. Layanan ini tidak menjawab saat diuji, lihat #46.

### 26. `GET /v1/api/list/model/glosarium/key/{key}`

- **Guna:** daftar istilah. Berlaku nasional, jadi tidak ada `domain`.
- **Jalur:** `key`.
- **Kueri:** `prefix` = satu huruf awal; `page`; `perpage` = 1 sampai 500.
- **Respons:** A. Item: `_index`, `_type`, `_id`, `_score`, dan `_source`. Isi `_source`:
  - pengenal: `konten`, `jenis`, `id`, `idSds`
  - istilah: `konsep`, `konsep_en`, `definisi`, `definisi_en`
  - satuan dan ukuran: `satuan`, `satuan_en`, `ukuran`, `ukuran_en`
  - sumber: `sumberData`, `sumberData_en`, `sumberKonten`, `sumberKonten_en`
  - indikator: `noIndikator`, `judulIndikator`, `judulIndikator_en`
  - klasifikasi: `namaKlasifikasi`, `namaKlasifikasi_en`
  - penanda: `flagSds`, `Endpoint`, `flag`
- **AcuanData:** tidak.

### 27. `GET /v1/api/view/model/glosarium/id/{id}/lang/{lang}/key/{key}`

- **Guna:** satu istilah.
- **Jalur:** `id` = nomor istilah (bilangan bulat); `lang` (`ind`, `eng`); `key`.
- **Kueri:** tidak ada.
- **Respons:** A dengan satu item, bukan B. Isinya sama dengan endpoint 26.
- **AcuanData:** tidak.
- **Catatan:** gagal dengan HTTP 400 dan pesan "This service is currently unavailable", lihat #46.

## SDGs dan SDDS

SDGs adalah Tujuan Pembangunan Berkelanjutan. SDDS (*Special Data Dissemination Standard*) adalah standar penyebaran data dari IMF. Kedua endpoint ini hanya memberi daftar tabel. Angkanya dibaca lewat endpoint 10.

Dokumentasi juga punya katalog id variabel: 259 baris SDGs (252 id berbeda) dan 63 baris SDDS. Semua baris SDDS bertanda `data`, yaitu tabel dinamis. Daftar SDDS disebut berubah tiap tahun tanpa pemberitahuan.

### 28. `GET /v1/api/list/model/sdgs/domain/0000/key/{key}`

- **Guna:** daftar tabel SDGs. Domain selalu `0000`.
- **Jalur:** `key`.
- **Kueri:** `goal` = nomor tujuan, 1 sampai 17.
- **Respons:** A. Dokumentasi tidak menjelaskan isi item. Teramati: `sdgs_goal`, `sdgs_goal_name`, `sdgs_id`, `id_variabel`, `title`, `id_subject`, `sub_name`, `def`, `notes`, `vertical`, `unit`, `id_grafik`, `nama_grafik`, `meta_activity`, `meta_var`.
- **AcuanData:** tidak. Kita memakai layanan SDGs yang terpisah (53, 57, 59).
- **Catatan:** jawaban berhalaman walau `page` tidak ditulis (#45).

### 29. `GET /v1/api/list/model/sdds/domain/0000/key/{key}`

- **Guna:** daftar tabel SDDS. Domain selalu `0000`.
- **Jalur:** `key`.
- **Kueri:** tidak ada yang ditulis.
- **Respons:** A. Dokumentasi tidak menjelaskan isi item. Teramati: `var_id`, `title`, `sub_id`, `sub_name`, `def`, `notes`, `vertical`, `unit`, `graph_id`, `graph_name`.
- **AcuanData:** tidak.
- **Catatan:** jawaban berhalaman walau `page` tidak ditulis (#45).

## Klasifikasi statistik

KBLI adalah Klasifikasi Baku Lapangan Usaha Indonesia. KBKI adalah Klasifikasi Baku Komoditas Indonesia. Layanan ini tidak menjawab saat diuji, lihat #46.

### 30. `GET /v1/api/list/model/{model}/key/{key}`

- **Guna:** daftar golongan dalam satu klasifikasi.
- **Jalur:** `model` = `kbli2009`, `kbli2015`, `kbli2017`, `kbli2020`, atau `kbki2015`; `key`.
- **Kueri:** `page`; `perpage` (bilangan bulat); `level` = tingkat golongan:
  - KBLI: `kategori`, `golongan pokok`, `golongan`, `subgolongan`, `kelompok`
  - KBKI: `seksi`, `divisi`, `kelompok`, `kelas`, `subkelas`, `kelompok komoditas`
- **Respons:** A. Item: `_index`, `_type`, `_id`, `_score`, dan `_source` berisi `id`, `source`, `judul`, `title`, `deskripsi`, `description`, `last_update`, `url`, `level`, `sebelumnya`. Contoh dokumentasi juga memuat `konten` dan `jenis`.
- **AcuanData:** tidak.
- **Catatan:** kueri `level` bertipe teks bebas di `openapi.yaml`. Nilai di atas hanya disebut dalam uraiannya.

### 31. `GET /v1/api/view/model/{model}/lang/{lang}/id/{id}/key/{key}`

- **Guna:** satu golongan beserta uraian dan golongan lama yang digantikannya.
- **Jalur:** `model` = `kbli2009`, `kbli2015`, `kbli2017`, `kbli2020`, atau `kbki2015`; `lang` (`ind`, `eng`); `id` = id golongan (teks), misalnya `kbli_2020_011`; `key`.
- **Kueri:** tidak ada.
- **Respons:** A, bukan B. Isinya sama dengan endpoint 30.
- **AcuanData:** tidak.
- **Catatan:** gagal dengan HTTP 400. BPS menolak nama `model` yang memuat angka ("may contain letters, hyphens (-), and underscores (_) only"), padahal semua nama KBLI dan KBKI memuat angka. Dokumentasi memberi contoh id `kbki_2020_012`, padahal pilihan `model` hanya memuat `kbki2015`. Pola id untuk KBKI jadi tidak jelas.

## Ekspor-impor

HS (*Harmonized System*) adalah kode barang dagangan internasional. Dua angka pertama menunjuk kelompok besar yang disebut bab.

### 32. `GET /v1/api/dataexim/sumber/{sumber}/periode/{periode}/kodehs/{kodehs}/jenishs/{jenishs}/tahun/{tahun}/key/{key}`

- **Guna:** nilai dan berat bersih ekspor atau impor menurut kode HS, pelabuhan, dan negara.
- **Jalur:**
  - `sumber` = `1` ekspor, `2` impor
  - `periode` = `1` bulanan, `2` tahunan
  - `kodehs` = satu atau beberapa kode HS. Dokumentasi menulis pemisah `;`, tetapi yang diterima koma dan paling banyak 20 kode (#21)
  - `jenishs` = `1` kode dua angka, `2` kode HS lengkap menurut daftar tahun itu
  - `tahun` = tahun 4 angka; jawaban berisi dua tahun juga pernah didapat (#22)
  - `key`
- **Kueri:** tidak ada.
- **Respons:** E. `metadata`: `source`, `value`, `netweight`, `kodehs`, `pod`, `ctr`, `tahun`. Baris: `value` (dolar AS), `netweight` (kilogram), `kodehs`, `pod` (pelabuhan), `ctr` (negara), `tahun`. Teramati: `jenishs` (edisi HS), dan `bulan` pada data bulanan (#25).
- **AcuanData:** ya, `trade.py` (`_fetch`).
- **Catatan:** satu baris adalah satu pasangan pelabuhan dan negara. Total harus dijumlah sendiri. Jam pada `source` diberi label yang salah (#24).

### 33. `GET /v1/api/list/model/year-exim-data/key/{key}`

- **Guna:** daftar tahun yang punya data ekspor-impor.
- **Jalur:** `key`.
- **Kueri:** tidak ada.
- **Respons:** A. Item: `year`, `deskripsi`, `description`.
- **AcuanData:** ya, `trade.py` (`_years`).
- **Catatan:** saat diuji hanya ada 2023, 2024, 2025, dan 2026 (#23).

### 34. `GET /v1/api/list/model/port/key/{key}`

- **Guna:** daftar pelabuhan.
- **Jalur:** `key`.
- **Kueri:** `page`; `limit`. Teramati: `keyword` juga berfungsi (#28).
- **Respons:** A. Item: `id`, `port`, `id_prov` (kode provinsi 4 angka), `prov`.
- **AcuanData:** ya, `catalog.py` (`lookup`, jenis `port`).

### 35. `GET /v1/api/list/model/country/key/{key}`

- **Guna:** daftar negara.
- **Jalur:** `key`.
- **Kueri:** `page`; `limit`. Teramati: `keyword` juga berfungsi (#28).
- **Respons:** A. Item: `id`, `country`.
- **AcuanData:** ya, `catalog.py` (`lookup`, jenis `country`).

### 36. `GET /v1/api/list/model/hs-code/key/{key}`

- **Guna:** daftar kode HS beserta uraian barang.
- **Jalur:** `key`.
- **Kueri:** `type` = `1` kode dua angka, `2` kode HS lengkap; `keyword`; `page`; `limit`.
- **Respons:** A. Item: `id`, `text`, `hs` (edisi, misalnya `hs2022`).
- **AcuanData:** ya, `catalog.py` (`_goods`).
- **Catatan:** satu halaman paling banyak 100 item (#26). Daftar mencampur semua edisi sejak 2008 (#27).

## Sensus

Kelompok ini memakai nomor layanan di jalur (`id/37` sampai `id/41`). Info halamannya tidak bisa dipercaya, lihat #34.

### 37. `GET /v1/api/interoperabilitas/datasource/sensus/id/37/key/{key}`

- **Guna:** daftar kegiatan sensus.
- **Jalur:** `key`.
- **Kueri:** tidak ada.
- **Respons:** A. Item: `id` (dipakai sebagai `kegiatan`), `kegiatan`, `tahun_kegiatan`.
- **AcuanData:** ya, `census.py` (`events`).
- **Catatan:** saat diuji ada empat: `sp2010`, `sp2020`, `sp2022`, `st2023`.

### 38. `GET /v1/api/interoperabilitas/datasource/sensus/id/38/kegiatan/{kegiatan}/key/{key}`

- **Guna:** daftar topik satu sensus.
- **Jalur:** `kegiatan` = id sensus dari endpoint 37 (teks); `key`.
- **Kueri:** tidak ada.
- **Respons:** A. Item: `id`, `topik`, `topic`, `id_kegiatan`, `kegiatan`, `event`, `alias_kegiatan`, `alias_event`.
- **AcuanData:** ya, `census.py` (`datasets`).

### 39. `GET /v1/api/interoperabilitas/datasource/sensus/id/39/kegiatan/{kegiatan}/key/{key}`

- **Guna:** daftar wilayah satu sensus.
- **Jalur:** `kegiatan` = id sensus (teks); `key`.
- **Kueri:** tidak ada.
- **Respons:** A. Item: `id` (dipakai sebagai `wilayah_sensus`), `kode_mfd`, `nama`, `slug`. Teramati: `kode_mfd` berisi `0` untuk Indonesia, 2 angka untuk provinsi, 4 angka untuk kabupaten atau kota, dan 7 angka untuk tingkat di bawahnya.
- **AcuanData:** ya, `census.py` (`_area_id`).
- **Catatan:** gagal untuk `sp2020` dan `sp2022` (#29).

### 40. `GET /v1/api/interoperabilitas/datasource/sensus/id/40/kegiatan/{kegiatan}/topik/{topik}/key/{key}`

- **Guna:** daftar kumpulan data dalam satu topik sensus.
- **Jalur:** `kegiatan` = id sensus (teks); `topik` = id topik dari endpoint 38 (bilangan bulat); `key`.
- **Kueri:** tidak ada.
- **Respons:** A. Item menurut dokumentasi: `id`, `id_topik`, `topic`, `id_kegiatan`, `Nama`, `deskripsi`. Kenyataannya nama field berbeda, lihat #33.
- **AcuanData:** ya, `census.py` (`datasets`).

### 41. `GET /v1/api/interoperabilitas/datasource/sensus/id/41/kegiatan/{kegiatan}/wilayah_sensus/{wilayah_sensus}/dataset/{dataset}/key/{key}`

- **Guna:** angka sensus untuk satu wilayah dan satu kumpulan data.
- **Jalur:** `kegiatan` = id sensus (teks); `wilayah_sensus` = id wilayah dari endpoint 39 (bilangan bulat); `dataset` = id kumpulan data dari endpoint 40 (bilangan bulat); `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Objek kedua: `timestamp`, `status`, `data_count`, `data`. Baris: `id_wilayah`, `kode_wilayah`, `nama_wilayah`, `level_wilayah`, `id_indikator`, `nama_indikator`, `period`, `nilai`. Ada juga kolom kategori bernomor: `id_kategori_1`, `nama_kategori_1`, `id_item_kategori_1`, `kode_item_kategori_1`, dan `nama_item__kategori_1` (dengan dua garis bawah).
- **AcuanData:** ya, `census.py` (`_fetch`).
- **Catatan:** pada contoh selalu ada kategori 1 sampai 5; yang tidak dipakai berisi teks kosong. Jawaban satu wilayah memuat wilayah itu dan satu tingkat di bawahnya. Baris Indonesia punya `level_wilayah` = `null`. Lihat juga #30, #31, #32, dan #35.

## SIMDASI

SIMDASI adalah sumber tabel buku "Daerah Dalam Angka". Dokumentasi menyebutnya *Yearbook Dataset*. Semua memakai bentuk D. Selalu periksa `status` di objek kedua (#36).

Pada jawaban yang berhasil, objek kedua selalu memuat `status`, `condition`, `message`, `created`, dan `data`. Pada sebagian layanan ada `induk`, `wilayah`, `lingkup`, dan `versi`.

### 42. `GET /v1/api/interoperabilitas/datasource/simdasi/id/26/key/{key}`

- **Guna:** daftar kode MFD 7 angka untuk provinsi.
- **Jalur:** `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Dokumentasi tidak menjelaskan isi baris. Teramati: `kode`, `nama`, `satuan_lingkungan`, `satuan_lingkungan_en`. Ada 39 baris: 38 provinsi dan `0000000` untuk Indonesia.
- **AcuanData:** tidak. Kita membentuk kode MFD dari kode domain ditambah `000`.

### 43. `GET /v1/api/interoperabilitas/datasource/simdasi/id/27/parent/{parent}/key/{key}`

- **Guna:** daftar kode MFD kabupaten dan kota dalam satu provinsi.
- **Jalur:** `parent` = kode MFD provinsi, 7 angka; `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Baris teramati sama dengan endpoint 42.
- **AcuanData:** tidak.

### 44. `GET /v1/api/interoperabilitas/datasource/simdasi/id/28/parent/{parent}/key/{key}`

- **Guna:** daftar kode MFD kecamatan dalam satu kabupaten atau kota.
- **Jalur:** `parent` = kode MFD kabupaten atau kota, 7 angka; `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Baris teramati sama dengan endpoint 42.
- **AcuanData:** tidak.

### 45. `GET /v1/api/interoperabilitas/datasource/simdasi/id/22/wilayah/{wilayah}/key/{key}`

- **Guna:** daftar bab dan subjek tabel di satu wilayah.
- **Jalur:** `wilayah` = kode MFD 7 angka; `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Dokumentasi menggabungkan field subjek dan field tabel dalam satu daftar: `id`, `id_tabel`, `judul`, `judul_en`, `kode_tabel`, `ketersediaan_tahun`, `id_subject`, `bab`, `bab_en`, `subject`, `subject_en`, `mms_id`, `mms_subject`, `tabel`. Isi nyata endpoint ini lebih sedikit, lihat #37.
- **AcuanData:** tidak.

### 46. `GET /v1/api/interoperabilitas/datasource/simdasi/id/34/key/{key}`

- **Guna:** daftar tabel induk, yaitu rancangan tabel yang dipakai semua wilayah.
- **Jalur:** `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Dokumentasi tidak menjelaskan isi baris. Teramati: `id_tabel`, `judul`, `judul_en`, `kode_tabel_nasional`, `kode_tabel_provinsi`, `kode_tabel_kabkota`, `kl_penanggungjawab`, `level_penyajian`, `id_subject`, `bab`, `bab_en`, `subject`, `subject_en`, `mms_id`, `mms_subject`. Saat diuji ada 155 tabel.
- **AcuanData:** tidak.

### 47. `GET /v1/api/interoperabilitas/datasource/simdasi/id/36/id_tabel/{id_tabel}/key/{key}`

- **Guna:** rincian satu tabel induk.
- **Jalur:** `id_tabel` = id tabel (teks); `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Dokumentasi tidak menjelaskan isinya. Teramati `data` berupa objek, bukan larik: `judul`, `judul_en`, `kode_tabel_nasional`, `kode_tabel_provinsi`, `kode_tabel_kabkota`, `penanggung_jawab`, `tipe_tabel`, `kolom`, `level_penyajian`, `id_subject`, `bab`, `bab_en`, `subject`, `subject_en`, `mms_id`, `mms_subject`.
- **AcuanData:** tidak.

### 48. `GET /v1/api/interoperabilitas/datasource/simdasi/id/23/wilayah/{wilayah}/key/{key}`

- **Guna:** semua tabel yang tersedia untuk satu wilayah.
- **Jalur:** `wilayah` = kode MFD 7 angka; `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Baris: `id_tabel`, `judul`, `judul_en`, `kode_tabel`, `ketersediaan_tahun` (larik tahun), `id_subject`, `bab`, `bab_en`, `subject`, `subject_en`, `mms_id`, `mms_subject`. Teramati: `latest_update`.
- **AcuanData:** ya, `yearbook.py` (`tables`).

### 49. `GET /v1/api/interoperabilitas/datasource/simdasi/id/24/wilayah/{wilayah}/id_subjek/{id_subjek}/key/{key}`

- **Guna:** tabel satu wilayah yang dibatasi pada satu subjek.
- **Jalur:** `wilayah` = kode MFD 7 angka; `id_subjek` = `mms_id` dari endpoint 45 (teks), bukan `id` atau `id_subject`; `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Baris sama dengan endpoint 48.
- **AcuanData:** tidak.
- **Catatan:** berhasil dengan `id_subjek` = `519`. Nilai contoh `516` pada dokumentasi meragukan (#38).

### 50. `GET /v1/api/interoperabilitas/datasource/simdasi/id/25/wilayah/{wilayah}/tahun/{tahun}/id_tabel/{id_tabel}/key/{key}`

- **Guna:** isi satu tabel untuk satu wilayah dan satu tahun.
- **Jalur:** `wilayah` = kode MFD 7 angka; `tahun` = satu tahun (bilangan bulat) dari `ketersediaan_tahun`; `id_tabel` = id tabel dari endpoint 48 (teks); `key`.
- **Kueri:** tidak ada.
- **Respons:** D. Dokumentasi tidak menjelaskan isinya. Teramati pada objek kedua:
  - judul: `judul_tabel`, `judul_tabel_en`, `lingkup`, `lingkup_id`, `lingkup_en`, `tahun_data`, `wilayah`
  - subjek: `id_subject`, `bab`, `bab_en`, `subject`, `subject_en`, `mms_id`, `mms_subject`
  - asal: `penanggung_jawab`, `sumber`, `catatan`, `versi`, `change_log`, `table_created`, `table_updated` (tidak selalu ada), `cached_at`
  - pilihan tahun: `list_tahun_data` (tidak urut)
  - `kolom`: objek berisi kode kolom, dengan `nama_variabel`, `nama_variabel_en`, `tipe`, `angka_desimal_dibelakang_koma`, `satuan`, `satuan_en`, dan beberapa `metadata_…`. Sebagian kolom punya `unit_multiplier` (pangkat sepuluh, misalnya `3`) dan `unit_multiplier_desc` (`ribu`) dengan `satuan` kosong
  - `keterangan_data`: arti tanda, misalnya `*` untuk angka sementara dan `...` untuk data tidak tersedia
  - `data`: baris berisi `label`, `label_raw`, `satuan`, `kode_wilayah`, dan `variables`
- **Cara membaca sel:** `variables` berisi kode kolom dengan `value`, `value_raw`, dan `value_code` (tanda). Angka berupa teks dengan ejaan Indonesia, misalnya `1.127,57`. Sel kosong berada di luar `variables` (#41).
- **AcuanData:** ya, `yearbook.py` (`_year`).

## Pencarian

### 51. `GET /v1/searching/content/domain/{domain}/model/{model}/key/{key}`

- **Guna:** mencari satu jenis bahan di satu domain. Perhatikan jalurnya `/v1/searching`, bukan `/v1/api`.
- **Jalur:** `domain`; `model` = `tablestatistic`, `publication`, `pressrelease`, `news`, atau `infographic`; `key`.
- **Kueri:**
  - `page` (wajib menurut dokumentasi)
  - `keyword`
  - `from`, `to` = batas tanggal, format `YYYY-MM-DD`
  - `classification` = id subjek CSA dari endpoint 5
  - `lang` (`ind`, `eng`)
  - `perpage`
- **Respons:** A. Dokumentasi tidak menjelaskan isi item. Teramati: `id`, `domain`, `title`, `body`, `url`, `thumbnail`, `released`, `updated`, `category`, `classification`, `subject`, `relevance`. Untuk tabel, `category` berisi jenis tabel (`1`, `2`, `3`) dan `released` kosong.
- **AcuanData:** ya, `catalog.py` (`search`).
- **Catatan:** `/domain/{domain}` boleh dihilangkan untuk mencari di semua domain (#16). Uraian dokumentasi menyebut `statictable` sebagai pilihan `model`, tetapi daftar nilainya tidak memuatnya. Pakai `tablestatistic`.

## Akses SDGs

Layanan ini terpisah dari `/v1/api`. Kunci dikirim lewat header `Token`, bukan di alamat. Semua jawabannya memakai bentuk F.

### 52. `GET /v1/sdgs`

- **Guna:** memeriksa apakah kunci berlaku.
- **Header:** `Token`.
- **Jalur dan kueri:** tidak ada.
- **Respons:** F. `data.attributes.message` dan `data.attributes.status` (`active` bila kunci berlaku). `meta` memuat `locale`, `license`, `copyright`, `source`, `issued`, `developers`, `last_patched`.
- **AcuanData:** tidak.
- **Catatan:** teramati `status` bernilai `active` dan lisensi CC BY 4.0 di `meta`.

### 53. `GET /v1/sdgs/goals`

- **Guna:** daftar 17 tujuan SDGs.
- **Header:** `Token`.
- **Kueri:** `filters[name]` = nama tujuan; `filters[number]` = nomor tujuan. Keduanya teks.
- **Respons:** F. `data.sdgsGoals`: `id`, `number`, `name`, `description`.
- **AcuanData:** ya, `sdgs.py` (`goals`).
- **Catatan:** pada contoh, `id` selalu sama dengan `number`.

### 54. `GET /v1/sdgs/goals/{id}`

- **Guna:** satu tujuan SDGs.
- **Header:** `Token`.
- **Jalur:** `id` = id tujuan (teks).
- **Kueri:** tidak ada.
- **Respons:** F. `data.sdgsGoal`: field sama dengan endpoint 53.
- **AcuanData:** tidak.
- **Catatan:** sesuai dokumentasi.

### 55. `GET /v1/sdgs/indicators`

- **Guna:** daftar indikator SDGs beserta target dan tujuannya.
- **Header:** `Token`.
- **Kueri:** `filters[name]`, `filters[number]`, `filters[goal_id]`, `filters[goal_number]`, `filters[goal_name]`, `filters[target_id]`. Semua teks.
- **Respons:** F. `data.sdgsIndicators`: `id`, `number`, `name`, dan `sdgsTarget` yang memuat `sdgsGoal`. Tidak berhalaman.
- **AcuanData:** tidak.
- **Catatan:** tanpa saringan ada 300 indikator. Lima di antaranya bernama kosong.

### 56. `GET /v1/sdgs/indicators/{id}`

- **Guna:** satu indikator SDGs.
- **Header:** `Token`.
- **Jalur:** `id` = id indikator (teks).
- **Kueri:** tidak ada.
- **Respons:** F. `data.sdgsIndicator`: field sama dengan endpoint 55.
- **AcuanData:** tidak.
- **Catatan:** sesuai dokumentasi.

### 57. `GET /v1/sdgs/datasets`

- **Guna:** daftar kumpulan data SDGs.
- **Header:** `Token`.
- **Kueri:**
  - `page[number]` = nomor halaman. Dokumentasi menulis bilangan positif, tetapi hitungannya mulai dari 0 (#42)
  - `page[size]` = jumlah per halaman, mulai 1
  - saringan nama dan nomor: `filters[name]`, `filters[goal_id]`, `filters[goal_name]`, `filters[goal_number]`, `filters[target_id]`, `filters[target_name]`, `filters[target_number]`, `filters[indicator_id]`, `filters[indicator_name]`, `filters[indicator_number]`
  - hanya satu `filters[…]` per permintaan
- **Respons:** F. `data.sdgsDatasets` berisi `content`, `totalElements`, `totalPages`, `number`, `size`, `numberOfElements`, `first`, `last`, `empty`, `pageable`, `sort`. Isi `content`: `id`, `name`, `owner`, `subject`, `dateModified`, `sdgsIndicators`, `msIndikatorId`, `msVariableId`, `dataStructures`, `msKegiatan` (keterangan survei).
- **AcuanData:** ya, `sdgs.py` (`datasets`) dan `catalog.py` (`_sdgs`).
- **Catatan:** saat diuji ada 441 kumpulan data. Tanpa kueri, satu halaman berisi 10. Ukuran halaman 100 diterima.

### 58. `GET /v1/sdgs/datasets/{id}`

- **Guna:** keterangan singkat satu kumpulan data.
- **Header:** `Token`.
- **Jalur:** `id` = id kumpulan data (teks).
- **Kueri:** tidak ada.
- **Respons:** F. `data.sdgsDataset`: `id`, `name`, `owner`, `subject`, `dateModified`.
- **AcuanData:** tidak.
- **Catatan:** sesuai dokumentasi. `owner` dan `subject` kosong pada contoh.

### 59. `GET /v1/sdgs/datasets/{id}/{relationships}`

- **Guna:** angka satu kumpulan data.
- **Header:** `Token`.
- **Jalur:** `id` = id kumpulan data (teks); `relationships` = `data` atau `catalogue`.
- **Kueri:** tidak ada.
- **Respons:** F. Untuk `data`, larik angka ada di `data`. Untuk `catalogue`, larik yang sama ada di `data.data`, dan teramati juga `data.metadata`. Baris: `sdgsDataset`, `period`, `region` (`regionCode`, `regionLevel`, `regionName`), `itemCategory1` sampai `itemCategory5` (`categoryName`, `itemCategoryName`), `value`, `rse` (galat baku relatif).
- **AcuanData:** ya, `sdgs.py` (`_fetch`) dengan `catalogue`, karena metadatanya memuat nomor indikator, target, dan nama kegiatan statistik.
- **Catatan:** `value` dan `rse` berupa teks dengan titik desimal, berbeda dari SIMDASI. `categoryName` berisi nilai (`2-17 tahun`) dan `itemCategoryName` berisi nama kategorinya (`Umur`). Semua baris datang sekaligus (#44).

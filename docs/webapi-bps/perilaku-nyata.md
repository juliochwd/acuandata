# Perilaku nyata WebAPI BPS

Berkas ini mencatat tempat dokumentasi dan kenyataan berbeda, serta hal penting yang tidak ditulis dokumentasi. Semua pengujian dilakukan pada **23 Desember 2026** (2026-12-23). BPS bisa mengubah perilaku kapan saja, jadi uji ulang sebelum mengandalkan sebuah baris.

## Arti kolom bukti

| Tanda | Arti |
|---|---|
| **Rekaman** | Jawaban asli ada di repo, di `tests/fixtures/`. Alamat permintaan dan kode HTTP ikut tersimpan. |
| **Contoh** | Jawaban asli disimpan saat pengujian dan dikutip di bawah. Berkas lengkapnya tidak ikut repo. Alamat permintaan dan kode HTTP tidak ikut tersimpan, sehingga parameternya dibaca dari nama berkas dan isi jawaban. |
| **Uji langsung** | Permintaan dikirim ke BPS pada tanggal uji dan hasilnya ditulis di sini. |
| **Catatan** | Dari catatan pengujian, tanpa contoh tersimpan. |

Pada contoh jawaban, tanda `…` berarti bagian yang dipotong. Token unduhan diganti dengan TOKEN.

## Tabel perbedaan

Kolom "No" menuju contoh jawabannya.

### Galat dan jawaban kosong

| No | Endpoint | Kata dokumentasi | Yang terjadi | Bukti | Tanggal uji |
|---|---|---|---|---|---|
| [1](#n1) | semua | Satu bentuk galat: `status` = `Error`, `data-availability` = `not-available`, `data` berisi info halaman dan larik kosong. | Ada sembilan bentuk berbeda. Bentuk dari dokumentasi tidak pernah muncul pada jawaban yang tersimpan. Banyak kegagalan tetap ditulis `OK`. | Rekaman, Contoh | 2026-12-23 |
| [2](#n2) | `view` … `statictable` dan `view` … `pressrelease` | Id yang tidak ada dijawab `404`. | Tabel statis menjawab HTTP 200 dan `OK` dengan `data` teks kosong. Siaran pers menjawab HTTP 404 dengan `data` = `null`. | Rekaman | 2026-12-23 |
| [3](#n3) | `list/model/data`, `list/model/th` | Variabel yang tidak ada dijawab `404`. | Data dijawab `OK` dan `available` dengan semua larik kosong. Daftar periode dijawab HTTP 200, `list-not-available`. | Contoh (data), Rekaman (th) | 2026-12-23 |
| [4](#n4) | `list/model/data` | Periode yang tidak ada dijawab `404`. | Dijawab `OK` dan `available`. Label tetap ada, tetapi `tahun` dan `datacontent` kosong. | Contoh | 2026-12-23 |

### Data dinamis

| No | Endpoint | Kata dokumentasi | Yang terjadi | Bukti | Tanggal uji |
|---|---|---|---|---|---|
| [5](#n5) | `list/model/data` | Tidak ada batas jumlah periode. | Paling banyak 3 periode per permintaan. Rentang tampaknya dihitung dari banyaknya angka yang diminta, bukan dari tahun yang tersedia. | Contoh | 2026-12-23 |
| [6](#n6) | `list/model/data` | Pemisah `;` untuk daftar dan `:` untuk rentang. | Sesuai. Pemisah lain, termasuk koma, ditolak. Pesannya menyesatkan karena menyebut parameter wajib diisi. | Contoh | 2026-12-23 |
| [7](#n7) | `list/model/var` | Panduan menyebut sebagian daftar menerima `perpage`, tanpa merinci. Endpoint ini tidak menuliskannya. | `perpage` diabaikan tanpa pesan. Jawaban tetap 10 item dan sama persis. | Contoh | 2026-12-23 |
| [8](#n8) | `list/model/var` | Tidak ada `keyword`. | `keyword` berfungsi dan mempersempit daftar dari 1.767 menjadi 17 variabel. | Contoh | 2026-12-23 |
| [9](#n9) | `list/model/vervar` | Id ada di `vervar_id`, dan `vervar` adalah nama variabel vertikal. | Id ada di `kode_ver_id`, dan `vervar` adalah nama barisnya. Ada tambahan `var_id` dan `var_name`. | Contoh | 2026-12-23 |
| [10](#n10) | `list/model/data` | `val` bilangan bulat, `datacontent` objek, `vervar` menerima satu id. | `val` pada `turvar` bisa berupa teks `"0"`. `datacontent` menjadi larik saat kosong. Satu jawaban pernah berisi dua `vervar` pilihan. | Contoh | 2026-12-23 |
| [11](#n11) | `list/model/th`, `list/model/data` | `var` dan `lang` ditulis sebagai kueri. | Keduanya juga diterima sebagai bagian jalur. | Rekaman | 2026-12-23 |

### Tabel, pencarian, dan dokumen

| No | Endpoint | Kata dokumentasi | Yang terjadi | Bukti | Tanggal uji |
|---|---|---|---|---|---|
| [12](#n12) | `list/model/subjectcsa` | Tidak ada `page`. | Jawaban dibagi 4 halaman dan `page` berfungsi. Tanpa `page` hanya 10 dari 37 subjek yang terbaca. | Rekaman | 2026-12-23 |
| [13](#n13) | `list/model/tablestatistic` | Nama kategori ada di `subcat`. `id` hanya disebut teks. | Nama kategori ada di `subcat_name`. Ada tambahan `oldest_period`, `latest_period`, `last_update`. `id` adalah teks base64. | Uji langsung | 2026-12-23 |
| [14](#n14) | `view` … `tablestatistic` | `year` tidak wajib. | Untuk tabel SIMDASI, permintaan tanpa `year` tampaknya gagal dan dengan `year` berhasil. | Contoh | 2026-12-23 |
| [15](#n15) | `view` … `statictable` | Id subjek ada di `subj_id`. | Id subjek ada di `sub_id`. Ada tambahan `subcsa_id`, `subcsa`, `mapping`, `related`. Bentuk `cr_date` tidak seragam. | Rekaman, Contoh | 2026-12-23 |
| [16](#n16) | `searching/content` | `domain` wajib ada di jalur. | Tanpa `/domain/{domain}`, pencarian berlaku untuk semua domain. | Contoh | 2026-12-23 |
| [17](#n17) | `view` … `news` | Kategori ada di `newscat_id`. | Pada rincian, kategori ada di `news_type`. Pada daftar tetap `newscat_id`. | Contoh | 2026-12-23 |
| [18](#n18) | siaran pers dan publikasi | Contoh id: `brs-13342312` dan `pub-13342312`. | `brs_id` berupa angka. `pub_id` berupa 24 huruf dan angka heksadesimal. | Rekaman, Contoh | 2026-12-23 |

### Indikator strategis

| No | Endpoint | Kata dokumentasi | Yang terjadi | Bukti | Tanggal uji |
|---|---|---|---|---|---|
| [19](#n19) | `list/model/indicators` | Uraian ada di `desc`. | Tidak ada `desc`. Uraian ada di `name`. Ada tambahan `indicator_id`, `subject_csa`, `var`, `periode`, `category`, `hash_id`. | Contoh | 2026-12-23 |
| [20](#n20) | `list/model/indicators` | Tidak ada peringatan. | Kalimat pada `name` bertentangan dengan `value` atau `title` pada dua dari sepuluh item. | Contoh, Rekaman | 2026-12-23 |

### Ekspor-impor

| No | Endpoint | Kata dokumentasi | Yang terjadi | Bukti | Tanggal uji |
|---|---|---|---|---|---|
| [21](#n21) | `dataexim` | Beberapa `kodehs` dipisah `;`. | Harus dipisah koma, tanpa kode ganda, paling banyak 20 kode. | Contoh | 2026-12-23 |
| [22](#n22) | `dataexim` | `tahun` adalah satu tahun 4 angka. | Satu jawaban bisa memuat dua tahun. Menurut kode kita, tahunnya dipisah koma. | Contoh | 2026-12-23 |
| [23](#n23) | `dataexim`, `year-exim-data` | Contoh permintaan memakai tahun 2019. | Tahun yang tersedia hanya 2023 sampai 2026. Permintaan tanpa data dijawab `OK` dengan `list-not-available`. | Rekaman, Contoh | 2026-12-23 |
| [24](#n24) | `dataexim` | Contoh `metadata.source` tidak memuat jam. | Ada jam akses berlabel WIB, tetapi jamnya UTC. Selisihnya 7 jam. | Contoh, Rekaman | 2026-12-23 |
| [25](#n25) | `dataexim` | Baris berisi enam field, `tahun` berupa teks. | Ada tambahan `jenishs`, dan `bulan` pada data bulanan. `tahun` berupa bilangan. Ejaan negara berbeda dari daftar negara. | Contoh | 2026-12-23 |
| [26](#n26) | `list/model/hs-code` | `limit` tidak punya batas atas tertulis. | Satu halaman paling banyak 100 item. `per_page` tetap menulis angka yang diminta. | Contoh | 2026-12-23 |
| [27](#n27) | `list/model/hs-code` | Kode lengkap 8 angka. `keyword` mencari kata pada uraian. | Daftar mencampur semua edisi, mulai dari yang tertua. Kode edisi lama 9 atau 10 angka. `keyword` juga mencocokkan potongan kode di posisi mana pun. | Rekaman, Contoh | 2026-12-23 |
| [28](#n28) | `list/model/port`, `list/model/country` | Tidak ada `keyword`. | `keyword` berfungsi. Daftar pelabuhan bisa memuat baris ganda, sehingga `count` lebih besar dari `total`. | Uji langsung | 2026-12-23 |

### Sensus

| No | Endpoint | Kata dokumentasi | Yang terjadi | Bukti | Tanggal uji |
|---|---|---|---|---|---|
| [29](#n29) | `sensus/id/39` | Mengembalikan daftar wilayah. | Untuk `sp2020` dan `sp2022`, jawabannya halaman HTML di dalam larik JSON, dengan HTTP 200. | Rekaman (`sp2020`), Contoh (`sp2022`) | 2026-12-23 |
| [30](#n30) | `sensus/id/41` | `wilayah_sensus` diambil dari daftar wilayah sensus itu. | Daftar untuk `sp2020` rusak, tetapi datanya menerima id wilayah dari `st2023`. Kode BPS dan `slug` tidak diterima. | Rekaman, Contoh | 2026-12-23 |
| [31](#n31) | `sensus/id/39`, `sensus/id/41` | Id wilayah diambil per sensus. | Benar untuk `sp2010`. Daftarnya tidak punya satu pun id yang sama dengan `st2023`. Penolakan id `st2023` oleh `sp2010` berasal dari catatan pengujian, tanpa contoh tersimpan. | Contoh, Uji langsung, Catatan | 2026-12-23 |
| [32](#n32) | `sensus/id/41` | Kumpulan data yang tidak ada dijawab `404` dengan JSON. | Untuk `sp2010` jawabannya halaman HTML "tidak ditemukan" di dalam larik JSON. | Contoh | 2026-12-23 |
| [33](#n33) | `sensus/id/40` | Field `topic` dan `Nama`. `id_kegiatan` seperti `sp2020`. | Field `topik` dan `nama`. `id_kegiatan` berupa angka. | Rekaman | 2026-12-23 |
| [34](#n34) | semua `interoperabilitas` | Info halaman menjelaskan jumlah item. | Info halaman selalu 1 dari 1 dengan `total` = 1, juga saat ada ribuan item. | Rekaman, Contoh | 2026-12-23 |
| [35](#n35) | `sensus/id/41` | `timestamp` adalah waktu sinkronisasi terakhir. | Dua permintaan atas data yang sama, berselang enam menit, memberi waktu yang berbeda delapan jam. | Contoh | 2026-12-23 |

### SIMDASI (Daerah Dalam Angka)

| No | Endpoint | Kata dokumentasi | Yang terjadi | Bukti | Tanggal uji |
|---|---|---|---|---|---|
| [36](#n36) | `simdasi/id/25` | Tabel yang tidak ada dijawab `404` dengan `status` = `Error`. | `status` luar `OK` dan `available`. Status dalam `404` dan tidak ada `data`. | Contoh | 2026-12-23 |
| [37](#n37) | `simdasi/id/22` | Contoh jawabannya berisi baris tabel. | Isinya baris subjek dengan daftar id tabel di `tabel`. | Contoh | 2026-12-23 |
| [38](#n38) | `simdasi/id/24`, `searching/content` | Contoh nilai subjek: `516`. | Pada jawaban nyata, `516` adalah kode kategori, bukan subjek. Permintaan dengan `516` sendiri belum diuji. | Contoh | 2026-12-23 |
| [39](#n39) | `domain`, `simdasi/id/23` | Domain adalah titik awal untuk semua wilayah. | Provinsi 9200, 9500, 9600, dan 9700 tidak ada di daftar domain, tetapi ada di SIMDASI dan punya tabel. | Rekaman (9200), Contoh, Catatan (tabel 9500, 9600, 9700) | 2026-12-23 |
| [40](#n40) | halaman publik tabel SIMDASI | Tidak dibahas. | Halaman hanya terbuka bila alamatnya diakhiri `?year=YYYY`. Alamat dari pencarian tidak memuatnya. | Uji langsung | 2026-12-23 |
| [41](#n41) | `simdasi/id/25` | Isi baris tidak dijelaskan. | Sel kosong ditulis di luar `variables`. Bila semua sel kosong, `variables` menjadi larik kosong. | Contoh | 2026-12-23 |

### Layanan SDGs

| No | Endpoint | Kata dokumentasi | Yang terjadi | Bukti | Tanggal uji |
|---|---|---|---|---|---|
| [42](#n42) | `/v1/sdgs/datasets` | `page[number]` bilangan positif, mulai 1. | Hitungan mulai dari 0. `page[number]=1` adalah halaman kedua. | Rekaman | 2026-12-23 |
| [43](#n43) | `/v1/sdgs/datasets` | Hanya jawaban berhasil yang dijelaskan. | Parameter lain, misalnya `page` biasa, ditolak dengan larik `errors`. | Contoh | 2026-12-23 |
| [44](#n44) | `/v1/sdgs/datasets/{id}/{relationships}` | Tidak ada parameter halaman. | Semua baris datang sekaligus. Ada tambahan `links`, dan `metadata` pada `catalogue`. | Rekaman, Contoh | 2026-12-23 |
| [45](#n45) | `list/model/sdgs`, `list/model/sdds` | Tidak ada `page`, isi item tidak dijelaskan. | Jawaban berhalaman, 10 item per halaman. `page` dan `perpage=100` berfungsi. | Contoh | 2026-12-23 |

### Layanan yang tidak menjawab dan batas permintaan

| No | Endpoint | Kata dokumentasi | Yang terjadi | Bukti | Tanggal uji |
|---|---|---|---|---|---|
| [46](#n46) | `list/model/glosarium`, `list/model/{model}` untuk KBLI dan KBKI | Mengembalikan daftar. | Semua percobaan gagal dengan pesan layanan tidak tersedia. Kode HTTP 500 dan percobaan KBKI berasal dari catatan pengujian, tanpa contoh tersimpan. | Contoh, Catatan | 2026-12-23 |
| [47](#n47) | semua | Contoh header memakai angka 9999999. Tidak ada batas tertulis. | Header menyebut 60 permintaan per menit, 1.000 per jam, dan 10.000 per hari. | Uji langsung | 2026-12-23 |
| [48](#n48) | `list/model/data`, tabel nasional menurut kabupaten/kota | Tidak disebutkan. | 26 kabupaten/kota di Papua tercantum dua kali, di bawah kode lama dan kode baru, dengan angka yang sama. | Uji langsung | 2026-12-23 |

---

### Isi tabel yang perlu diperiksa

Bukan perbedaan dengan dokumentasi, melainkan isi yang tampak keliru pada tanggal uji. BPS dapat memperbaikinya kapan saja. Yang bertanda
* dikenali AcuanData secara otomatis, sisanya dicatat pada catatan konsep tabel itu.

| Ref | Yang tampak keliru | Tanggal uji |
|---|---|---|
| `var:0000:1975` * | Satuannya "Ribu Jiwa", tetapi angka 2026 ditulis dalam jiwa (287.198.383; tahun 2025 284.438,8). | 2026-12-23 |
| `var:0000:1977` * | Satuannya "Ribu Rupiah". Pendapatan desa 2023 tertulis 129.735.536.929 dan 2024 tertulis 130.185. | 2026-12-23 |
| `simdasi:0000:elphU2NQeHZPQlhkRlZ5b1k2cUFwZz09` | Kolom tahun 2023 * dan 2025 bergeser. | 2026-12-23 |
| `var:0000:2753` | Berlabel KG, tetapi besarnya hanya masuk akal sebagai ton. | 2026-12-23 |
| `var:0000:126` | Semua baris 2021 sama persis dengan 2020. | 2026-12-23 |
| `var:0000:232` | Jumlah rumah sakit 2015 melonjak tidak wajar dari 2014. | 2026-12-23 |
| `var:0000:425` | Catatan kaki menyebut pembagi pengguna internet, tetapi angka satu wilayah berjumlah jauh di atas 100. | 2026-12-23 |
| `var:0000:2394` | Papua Selatan, Februari 2026: jumlah pengangguran tertulis 116.682, padahal angkatan kerja 222.103 dikurangi penduduk bekerja 210.435 adalah 11.668. | 2026-12-23 |
| `var:0000:173`, `var:0000:175` | Terdaftar, tetapi isinya tidak dikembalikan. | 2026-12-23 |

## Contoh jawaban

<a id="n1"></a>
### 1. Bentuk galat dan jawaban kosong tidak seragam

Enam bentuk pendek:

Sumber: `data_192_list.json`

```json
{"status":"error","message":"The maximum allowed number of years for the 'th' parameter is 3. …
```

Sumber: `glossary_a.json`

```json
{"status":"Error","message":"This service is currently unavailable"}
```

Sumber: `search_none.json`

```json
{"status":"OK","data-availability":"list-not-available","data":[]}
```

Sumber: `static_bad.json`

```json
{"status":"OK","data-availability":"list-not-available","data":""}
```

Sumber: `census_data.json`

```json
{"status":"list-not-available","data":""}
```

Sumber: `brs_view_bad.json`

```json
{"status":"error","data-availability":"unavailable","data":null}
```

Tiga bentuk lain ada di nomor [21](#n21) (larik `errors`), [29](#n29) (HTML di dalam larik), dan [36](#n36) (status dalam 404). Perhatikan juga bahwa `Error` kadang ditulis `error`, dan `data` bisa berupa larik, teks kosong, atau `null`.

<a id="n2"></a>
### 2. Rincian dengan id yang tidak ada

Tabel statis, `id/99999999`, HTTP 200. Sumber: `tests/fixtures/v1_api_view_domain_0000_model_statictable_lang_ind_id_99999999.json`

```json
{"status":"OK","data-availability":"list-not-available","data":""}
```

Siaran pers, `id/99999999`, HTTP 404. Sumber: `tests/fixtures/v1_api_view_domain_0000_model_pressrelease_lang_ind_id_99999999.json`

```json
{"status":"error","data-availability":"unavailable","data":null}
```

<a id="n3"></a>
### 3. Variabel yang tidak ada

Sumber: `data_badvar.json`

```json
{"status":"OK","data-availability":"available","last_update":null,"subject":[],"var":[],"turvar":[],
"labelvervar":[],"vervar":[],"tahun":[],"turtahun":[],"datacontent":[],"related":null}
```

Daftar periode untuk `var/99999`, HTTP 200. Sumber: `tests/fixtures/v1_api_list_model_th_domain_3500_var_99999.json`

```json
{"status":"OK","data-availability":"list-not-available","data":""}
```

Tanda pasti bahwa variabel tidak ada adalah `var` yang kosong. Kode HTTP 200 pada permintaan data berasal dari catatan pengujian, tanpa contoh tersimpan.

<a id="n4"></a>
### 4. Periode yang tidak ada

Sumber: `data_badperiod.json`

```json
{"status":"OK","data-availability":"available","last_update":"2026-08-05 12:36:39",
… "tahun":[],"turtahun":[{"val":61,"label":"Semester 1 (Maret)"}, …
"datacontent":[],"related":null}
```

<a id="n5"></a>
### 5. Paling banyak 3 periode

Sumber: `data_192_multi.json`

```json
{"status":"error","message":"The maximum allowed number of years for the 'th' parameter is 3. You provided 5. Please reduce the number of years accordingly"}
```

Sumber: `data_192_all.json`

```json
… You provided 32. Please reduce the number of years accordingly"}
```

Variabel 192 hanya punya 20 periode, tetapi pesan kedua menyebut 32. Jadi server tampaknya menghitung semua angka di dalam rentang. Permintaan dengan tiga periode (`th/124;125;126`) berhasil, sumber: `tests/fixtures/v1_api_list_model_data_domain_3500_var_497_th_124_125_126_lang_ind.json`.

<a id="n6"></a>
### 6. Pemisah pada `th`

Sumber: `th_range.json`

```json
{"status":"error","message":"'th' parameter is required (integer), separated by colon (:) for range or semicolon (;) for multiple values"}
```

Permintaan aslinya tidak tersimpan. Bahwa pemicunya adalah koma berasal dari catatan pengujian, tanpa contoh tersimpan.

<a id="n7"></a>
### 7. `perpage` diabaikan pada daftar variabel

Sumber: `var_perpage.json`, isinya sama persis dengan `var_list.json`

```json
"data":[{"page":1,"pages":177,"per_page":10,"count":10,"total":1767},[{"var_id":70, …
```

<a id="n8"></a>
### 8. `keyword` berfungsi pada daftar variabel

Sumber: `var_keyword.json`

```json
"data":[{"page":1,"pages":2,"per_page":10,"count":10,"total":17},[{"var_id":182,"title":"Garis Kemiskinan (Rupiah/Kapita/Bulan) Menurut Daerah", …
```

Kata kunci tampaknya dicocokkan dengan judul dalam bahasa yang diminta. `var_eng.json`, daftar variabel dengan `lang=eng`, kembali kosong. Parameter lengkapnya tidak tersimpan, jadi ini belum pasti.

<a id="n9"></a>
### 9. Nama field pada daftar variabel vertikal

Sumber: `vervar_192.json`

```json
{"kode_ver_id":1100,"vervar":"ACEH","item_ver_id":2,"group_ver_id":1,"name_group_ver_id":"38 Provinsi","var_id":192,"var_name":"Persentase Penduduk Miskin (P0) Menurut Provinsi dan Daerah"}
```

Id yang muncul di `datacontent` adalah `kode_ver_id` (`1100`), bukan `item_ver_id`.

<a id="n10"></a>
### 10. Jenis data yang berubah-ubah

Sumber: `tests/fixtures/v1_api_list_model_data_domain_7300_var_440_th_124_125_126_lang_ind.json`

```json
"turvar":[{"val":"0","label":"Tidak ada"}],"labelvervar":"Kabupaten/Kota","vervar":[{"val":1,"label":"Kepulauan Selayar"}, …
```

Bagian jalur `/domain/0000/var/192/vervar/3500;9999/th/125;126`, uji langsung 23 Desember 2026:

```json
"vervar":[{"val":3500,"label":"JAWA TIMUR"},{"val":9999,"label":"INDONESIA"}],"tahun":[{"val":125,"label":"2025"},{"val":126,"label":"2026"}], …
```

Contoh kedua menunjukkan saringan `vervar` bisa memuat lebih dari satu id, dengan pemisah `;`. Contoh pertama juga menunjukkan bahwa kantor daerah memakai `val` sendiri (`1`), bukan kode BPS (`7301`).

<a id="n11"></a>
### 11. Parameter sebagai bagian jalur

Kedua alamat ini dijawab HTTP 200:

```text
/v1/api/list/model/th/domain/0000/var/1/key/<BPS_API_KEY>
/v1/api/list/model/data/domain/3500/var/497/th/124;125;126/lang/ind/key/<BPS_API_KEY>
```

Sumber: `tests/fixtures/v1_api_list_model_th_domain_0000_var_1.json`

```json
"data":[{"page":1,"pages":5,"per_page":10,"count":10,"total":48},[{"th_id":126,"th":"2026","var_id":1,"var_name":"Inflasi Bulanan (M-to-M)"}, …
```

Rekaman hanya memuat `lang/ind`, yang sama dengan nilai bawaan. Bentuk jalur `lang/eng` belum punya bukti tersimpan.

<a id="n12"></a>
### 12. Subjek CSA dibagi halaman

Sumber: `tests/fixtures/v1_api_list_model_subjectcsa_domain_3500_page=4.json`

```json
"data":[{"page":4,"pages":4,"per_page":10,"count":7,"total":37},[{"sub_id":563, …
```

<a id="n13"></a>
### 13. Daftar tabel menurut subjek CSA

Uji langsung 23 Desember 2026.

```json
{"id":"ZG1oc2JVcHZhVkpSVDFscmQxTTVTMWxqT1hwMFVUMDkjMyMzNTAw","title":"Garis Kemiskinan, Jumlah, dan Persentase Penduduk Miskin di Provinsi Jawa Timur","oldest_period":2015,"latest_period":2025,"id_subject":563, …
"id_subcat":516,"subcat_name":"Statistik Lingkungan Hidup dan Multi-domain","tablesource":"3","last_update":"2026-02-05 11:20:14"}
```

Bila `id` dibuka dari base64, hasilnya `dmhsbUpvaVJRT1lrd1M5S1ljOXp0UT09#3#3500`: id tabel, jenis tabel, dan kode wilayah.

<a id="n14"></a>
### 14. Tabel SIMDASI lewat `view` … `tablestatistic`

Dengan id tabel di atas, tanpa `year`:

```json
{"status":"Error","message":"Tabel tidak ditemukan"}
```

Dengan `/year/2025`:

```json
"judul_tabel":"Garis Kemiskinan, Jumlah, dan Persentase Penduduk Miskin di Provinsi Jawa Timur, 2025", …
```

Keduanya diuji langsung pada 23 Desember 2026.

<a id="n15"></a>
### 15. Rincian tabel statis

Sumber: `static_1494.json`

```json
"data":{"table_id":1494,"sub_id":23,"subcsa_id":563,"subcsa":"Kondisi Tempat Tinggal, Kemiskinan, dan Permasalahan Sosial Lintas Sektor", …
"cr_date":"2014-01-30 00:00:00","updt_date":"2018-01-05 00:00:00","size":"0.03 MB", …
```

Tabel lain menulis tanggal tanpa jam. Sumber: `static_ntt.json`

```json
"cr_date":"2023-02-09","updt_date":"2023-02-09", …
```

<a id="n16"></a>
### 16. Pencarian tanpa domain

Sumber: `search_nodomain.json`

```json
"data":[{"page":1,"pages":4100,"per_page":10,"count":10,"total":40999},[{"id":"MTI4NiMy","domain":"1500", …
```

Sepuluh hasil pertama berasal dari sembilan domain berbeda. Kode kantor tiap hasil ada di `domain`.

<a id="n17"></a>
### 17. Kategori berita

Daftar. Sumber: `news_list.json`

```json
{"news_id":941,"newscat_id":"Statistik Lain", …
```

Rincian. Sumber: `news_view.json`

```json
"data":{"news_id":941,"news_type":"Statistik Lain","newscat_name":"Kegiatan Statistik Lainnya", …
```

<a id="n18"></a>
### 18. Bentuk id dokumen

Sumber: `brs_view.json`

```json
"data":{"brs_id":171273,"subj_id":12, …
```

Uji langsung 23 Desember 2026:

```json
"data":{"pub_id":"53a51c3ca566561a72d10bde","title":"Provinsi Jawa Timur Dalam Angka 2024", …
```

<a id="n19"></a>
### 19. Field indikator strategis

Sumber: `indicators.json`

```json
"title":"Tingkat Pengangguran Terbuka, Februari 2026","name":"","data_source":"Survei Angkatan Kerja Nasional(Sakernas)","value":4.68,"unit":"Persen","periode":"Februari 2026","category":2, …
```

`name` bisa kosong, dan pada sebagian item berisi catatan sumber, bukan uraian.

<a id="n20"></a>
### 20. Kalimat indikator bertentangan dengan angkanya

Sumber: `indicators.json`

```json
"title":"Inflasi Month to Month, November 2026","name":"Tingkat inflasi month-to-month (m-to-m) November 2026 sebesar -0.44 persen","data_source":"BPS","value":-0.04, …
"title":"Inflasi Year on Year, November 2026","name":"Pada Oktober 2026 terjadi inflasi year-on-year (y-on-y) sebesar 3,01 persen","data_source":"BPS","value":3.01, …
```

Pada item pertama, tabel dinamis 2262 memberi -0,04 untuk Indonesia bulan November 2026. Jadi `value` yang benar dan kalimatnya salah. Sumber: `tests/fixtures/v1_api_list_model_data_domain_0000_var_2262_th_126_lang_ind.json`.

<a id="n21"></a>
### 21. Pemisah `kodehs`

Sumber: `exim_semis.json`

```json
{"errors":[{"status":400,"code":"invalid_parameter","title":"Invalid Query Parameter","detail":"Invalid. The 'kodehs' must be Numeric only, variable length, comma-separated, unique. Maximum of 20 entries","source":{"parameter":"kodehs"}}]}
```

Untuk kode dua angka, pesan yang serupa ada di `exim_multi.json`. Dengan koma, dua bab sekaligus berhasil: `exim_comma.json` memuat 561 baris bab 09 dan 285 baris bab 18.

<a id="n22"></a>
### 22. Dua tahun dalam satu jawaban

Sumber: `exim_2years.json`

```json
"kodehs":"[09] Kopi, teh, dan rempah-rempah","pod":"ACHMAD YANI (U)","ctr":"Jepang","tahun":2023}, …
```

Berkas ini memuat 540 baris tahun 2023 dan 561 baris tahun 2024. Alamat permintaannya tidak tersimpan. `trade.py` memakai koma, misalnya `tahun/2023,2024`. Apakah lebih dari dua tahun diterima belum diuji.

<a id="n23"></a>
### 23. Tahun ekspor-impor yang tersedia

Sumber: `tests/fixtures/v1_api_list_model_year-exim-data.json`

```json
[{"year":2026, … {"year":2025, … {"year":2024, … {"year":2023,"deskripsi":"Data ekspor / impor tahun 2023", …
```

Permintaan tanpa data. Sumber: `exim_old.json`

```json
{"status":"OK","data-availability":"list-not-available","metadata":{"source": … "data":[]}
```

Nama berkas kedua menunjukkan tahun lama, tetapi tahunnya sendiri tidak tersimpan.

<a id="n24"></a>
### 24. Jam berlabel WIB padahal UTC

Sumber: `exim_monthly.json`, disimpan pukul 18.12.51 WIB (11.12.51 UTC)

```json
"metadata":{"source":"Sumber : https://www.bps.go.id diakses pada 23-12-2026 11:12:51 WIB", …
```

SIMDASI pada menit yang sama menulis jam WIB yang benar. Sumber: `simdasi_detail.json`

```json
"created":"2026-12-23 18:12:28"
```

`meta.timestamp` pada layanan SDGs juga memakai UTC, tanpa menyebut zona waktu.

<a id="n25"></a>
### 25. Field tambahan pada baris ekspor-impor

Sumber: `exim_monthly_2d.json`

```json
{"jenishs":"hs2022","value":1260.3,"netweight":239,"kodehs":"[09] Kopi, teh, dan rempah-rempah","pod":"ATAMBUA","ctr":"Timor Leste","tahun":2025,"bulan":"[09] September"}
```

Daftar negara menulis nama yang sama dengan huruf besar. Sumber: `country.json`

```json
{"id":"TL","country":"TIMOR LESTE"}
```

Jadi samakan besar kecil huruf sebelum mencocokkan nama.

<a id="n26"></a>
### 26. Halaman kode HS paling banyak 100

Sumber: `hs_500.json`, diminta 500 item

```json
"data":[{"page":1,"pages":3,"per_page":500,"count":100,"total":203}, …
```

Pakai `pages` atau `count`, jangan `per_page`.

<a id="n27"></a>
### 27. Kode HS dari semua edisi

Sumber: `hs_500.json`, pencarian `0901`

```json
[{"id":"0810901000","text":"[0810901000] OTHER TROPICAL FRUITS FRESH","hs":"hs2008"}, …
{"id":"081090120","text":"[081090120] DURIAN FRESH","hs":"hs2009"}, …
```

Bab yang sama muncul sekali per edisi. Sumber: `hs_kw2.json`

```json
{"id":"03","text":"[03] Ikan, krustasea, dan moluska","hs":"hs2017"},{"id":"03","text":"[03] Ikan, krustasea, dan moluska","hs":"hs2022"}
```

Edisi baru ada di halaman belakang. Pencarian `09` dengan `type=2` menghasilkan 82 halaman, dan 20 halaman pertama hanya berisi edisi 2008 dan 2009. Sumber: uji langsung.

<a id="n28"></a>
### 28. `keyword` pada pelabuhan dan negara

Kedua contoh dari uji langsung 23 Desember 2026. `country?keyword=timor&limit=100`:

```json
"data":[{"page":1,"pages":1,"per_page":100,"count":1,"total":1},[{"id":"TL","country":"TIMOR LESTE"}]]
```

Baris ganda pada `port?keyword=belakang+padang&limit=100`:

```json
"data":[{"page":1,"pages":1,"per_page":100,"count":2,"total":1},[{"id":"IDBPD","port":"BELAKANG PADANG","id_prov":"2100","prov":"KEPULAUAN RIAU"},{"id":"IDBPD","port":"BELAKANG PADANG","id_prov":"2100","prov":"KEPULAUAN RIAU"}]]
```

<a id="n29"></a>
### 29. Halaman HTML di dalam larik JSON

`sp2020`, HTTP 200. Sumber: `tests/fixtures/v1_api_interoperabilitas_datasource_sensus_id_39_kegiatan_sp2020.json`

```text
["<!DOCTYPE html>\n<html lang=\"en-US\">\n\n<head>\n …
```

Judul halaman itu "Error (#1) | Badan Pusat Statistik". Jawaban `sp2022` berjudul sama.

<a id="n30"></a>
### 30. Id wilayah untuk SP2020

Uji langsung 23 Desember 2026. Id `98822` berasal dari daftar `st2023`:

```json
{"id":98822,"kode_mfd":"35","nama":"JAWA TIMUR","slug":"1689"}
```

Id itu diterima data `sp2020`:

```json
"status":200,"data_count":117,"data":[{"id_wilayah":"1949","kode_wilayah":"3517","nama_wilayah":"JOMBANG", …
```

Kode BPS `3500` dan `slug` `1689` dijawab kosong:

```json
{"status":"list-not-available","data":""}
```

`sp2022` juga menerima id `st2023`. Data Jawa Timur dari `census:sp2022:142` datang lengkap pada uji langsung 23 Desember 2026.

<a id="n31"></a>
### 31. Id wilayah SP2010 berbeda

Uji langsung 23 Desember 2026, kegiatan `sp2010`:

```json
{"id":91637,"kode_mfd":"35","nama":"JAWA TIMUR","slug":"1689"}
```

Jawa Timur adalah `91637` pada `sp2010` dan `98822` pada `st2023`. Daftar `sp2010` berisi 7.184 wilayah dan 33 provinsi. Daftar `st2023` berisi 7.841 wilayah dan 38 provinsi.

<a id="n32"></a>
### 32. Kumpulan data sensus yang tidak ada

Sumber: `sp2010_1.json`

```text
["<!DOCTYPE html>\n<html lang=\"\">\n\n<head>\n …
```

Judul halaman itu "Not Found (#404) | Badan Pusat Statistik". Id kumpulan data `sp2010` pada topik 1 dimulai dari 6, jadi id 1 memang tidak ada. Parameter permintaan disimpulkan dari nama berkas.

<a id="n33"></a>
### 33. Field kumpulan data sensus

Sumber: `tests/fixtures/v1_api_interoperabilitas_datasource_sensus_id_40_kegiatan_sp2020_topik_9.json`

```json
{"id":1,"id_topik":9,"topik":"Jumlah dan Distribusi Penduduk","id_kegiatan":1,"nama":"Jumlah Penduduk menurut Wilayah dan Jenis Kelamin","deskripsi":null}
```

<a id="n34"></a>
### 34. Info halaman yang tidak berubah

Sumber: `census_areas_st.json`, berisi 7.841 wilayah

```json
"data":[{"page":1,"pages":1,"per_page":1,"count":1,"total":1},[{"id":98808, …
```

Hitung sendiri panjang lariknya.

<a id="n35"></a>
### 35. Waktu pada data sensus

Disimpan pukul 11.13 UTC. Sumber: `census_data1.json`

```json
"timestamp":"2026-12-23 03:13:06","status":200,"data_count":105, …
```

Disimpan pukul 11.19 UTC, dengan angka yang sama persis. Sumber: `census_nat.json`

```json
"timestamp":"2026-12-23 11:18:25","status":200,"data_count":105, …
```

Jangan memakai `timestamp` sebagai tanggal data.

<a id="n36"></a>
### 36. Status luar OK, status dalam 404

Sumber: `simdasi_detail_badyear.json`

```json
{"status":"OK","data-availability":"available","data":[{"page":1,"pages":1,"per_page":1,"count":1,"total":1},{"status":404,"condition":"ERROR","message":"Tabel tidak ditemukan"}]}
```

<a id="n37"></a>
### 37. Daftar subjek SIMDASI

Sumber: `simdasi_subj.json`

```json
{"id":"K1hHenQ1MWFBcmJXaHY2RVJMcTNSUT09","bab":"Pemerintahan","bab_en":"Government","subject":"Sumber Daya Manusia","subject_en":"Human Resources","mms_id":534,"mms_subject":"Keuangan Pemerintah, Fiskal dan Statistik Sektor Publik","tabel":["RU82T3FSUlN6UHdVR0Z5N1pRUlNxZz09", …
```

<a id="n38"></a>
### 38. Nilai contoh `516`

Pada contoh nomor [13](#n13), `516` ada di `id_subcat` (kategori), sedangkan subjeknya `563`. Pada `simdasi_subj.json`, `mms_id` yang muncul berada di antara 519 dan 565, dan tidak ada `516`. Tabel 1.1.1 yang di dokumentasi memakai `516` sekarang memakai `540`. Sumber: `simdasi_tables.json`

```json
"kode_tabel":"1.1.1", … "mms_id":540,"mms_subject":"Statistik Regional dan Statistik Area Kecil"}
```

<a id="n39"></a>
### 39. Provinsi tanpa domain

| Kode | Provinsi | Di daftar domain | Di daftar wilayah SIMDASI |
|---|---|---|---|
| 9200 | Papua Barat Daya | tidak | ya |
| 9500 | Papua Selatan | tidak | ya |
| 9600 | Papua Tengah | tidak | ya |
| 9700 | Papua Pegunungan | tidak | ya |

Sumber: `simdasi_prov.json`

```json
{"kode":"9200000","nama":"Papua Barat Daya","satuan_lingkungan":"Provinsi","satuan_lingkungan_en":"Province"}
```

Papua Barat Daya punya 116 tabel. Sumber: `tests/fixtures/v1_api_interoperabilitas_datasource_simdasi_id_23_wilayah_9200000.json`

```json
"induk":"9200000","wilayah":"Provinsi Papua Barat Daya","data":[{"id_tabel":"QVRkWkZ6Nnh1ZEg0bzYycW5GMkpndz09", …
```

Tabel untuk 9500, 9600, dan 9700 juga ada, masing-masing 127, 119, dan 116 pada uji langsung 23 Desember 2026. Halaman publiknya terbuka di situs kantor asal: Papua Barat untuk 9200, dan Papua untuk tiga lainnya.

Publikasi provinsi ini terdaftar di domain kantor asal. Meminta publikasi dengan domain `9200` dijawab HTTP 500.

<a id="n40"></a>
### 40. Halaman publik tabel SIMDASI

Semua halaman publik BPS menjawab HTTP 200, juga untuk tabel yang tidak ada. Yang membedakan adalah judul halamannya. Tanpa `?year=`, judulnya "Gagal Memuat Tabel Statistik". Diuji langsung dengan tabel Jawa Barat dan Papua Barat Daya. Bentuk alamat yang terbuka:

```text
https://<provinsi>.bps.go.id/id/statistics-table/3/<id base64>/<judul>.html?year=2025
```

Tahunnya harus ada di `ketersediaan_tahun` tabel itu. Alamat yang diberikan pencarian tidak punya `?year=`. Uji langsung 23 Desember 2026:

```json
"url":"https://malangkota.bps.go.id/id/statistics-table/3/VUZwV01tSlpPVlpsWlRKbmMxcFhhSGhEVjFoUFFUMDkjMyMzNTcz/luas-daerah-dan-jumlah-pulau-menurut-kecamatan-di-kota-malang.html"
```

<a id="n41"></a>
### 41. Sel kosong pada tabel SIMDASI

Semua sel kosong. Sumber: `simdasi_detail_nat.json`

```json
{"label":"Golongan I/<i>Range I</i>","label_raw":"Golongan I","satuan":null,"kode_wilayah":null,"variables":[],"c1ei3rsqpg":"...","zrfcbucif8":"...","gqkbriexfi":"..."}
```

Sebagian sel kosong. Sumber: `sd_mis24.json`

```json
"rfjvseuuya":{"value":"26,52","value_raw":"26,52","value_code":null}},"kccgmyeycp":"...","rgg8f8m0ns":"...","ypai1qvxgk":"..."}
```

Angka sementara memuat HTML di `value`, sehingga lebih aman membaca `value_raw`. Sumber: `sd_pdrb.json`

```json
{"value":"42.405,23<sup>**</sup>","value_raw":"42.405,23","value_code":"**"}
```

<a id="n42"></a>
### 42. Halaman SDGs mulai dari 0

Permintaan dengan `page[size]=20` dan `filters[goal_id]=1`, diuji langsung:

| `page[number]` | Jumlah item | Id pertama |
|---|---|---|
| 0 | 20 | 1, 2, 354, 355, 356 |
| 1 | 9 | 358, 428, 429, 430, 431 |
| 2 | galat | - |

Jadi `page[number]=1` adalah halaman kedua. Urutannya juga tidak tetap: kedua halaman itu berisi 29 item, tetapi hanya 28 yang berbeda, karena satu muncul dua kali dan satu lagi hilang. Dengan `page[size]=100` ke-29 item datang utuh. Sumber: `tests/fixtures/v1_sdgs_datasets_page_5Bnumber_5D=0_page_5Bsize_5D=100_filters_5Bgoal_id_5D=1.json`

<a id="n43"></a>
### 43. Parameter yang ditolak layanan SDGs

Sumber: `sdgs_ds_p2.json`

```json
{"errors":[{"status":"400","title":"Invalid Parameters","detail":"Only filters[...] and page[number]/page[size] are allowed.","code":"DATASETS_001"}]}
```

Di sini `status` berupa teks, sedangkan pada nomor 21 berupa bilangan.

<a id="n44"></a>
### 44. Isi kumpulan data SDGs

Sumber: `sdgs_data.json`

```json
"links":{"self":"http://indah-api.bps.go.id/api/data/sdgs/datasets/2"},"data":[{"sdgsDataset":{"id":2, …
"period":"Maret 2018","region":{"regionCode":"","regionLevel":"Nasional","regionName":""}, …
```

Berkas itu memuat 42 baris. `sdgs_data_p2.json`, yang namanya menunjukkan percobaan halaman kedua, berisi 42 baris yang sama.

<a id="n45"></a>
### 45. Daftar SDGs dan SDDS berhalaman

Sumber: `sdds_list.json`

```json
"data":[{"page":1,"pages":7,"per_page":10,"count":10,"total":63},[{"var_id":1709, …
```

Sumber: `sdgs_list.json`

```json
"data":[{"page":1,"pages":2,"per_page":10,"count":10,"total":17},[{"sdgs_goal":"sdgs_1","sdgs_goal_name":"1. Tanpa Kemiskinan","sdgs_id":"10.1.1.(f)","id_variabel":1238, …
```

Jumlah 63 sama dengan jumlah baris SDDS pada katalog dokumentasi. Dengan `perpage=100`, daftar SDGs memuat 273 baris dan 248 id variabel yang berbeda.

<a id="n46"></a>
### 46. Glosarium dan klasifikasi tidak menjawab

Sumber: `glossary_retry.json` dan `kbli_retry.json`, percobaan ulang sekitar delapan menit setelah kegagalan pertama

```json
{"status":"Error","message":"This service is currently unavailable"}
```

Empat berkas glosarium dan tiga berkas KBLI berisi pesan yang sama. Tidak diketahui apakah gangguan ini sementara.

<a id="n47"></a>
### 47. Batas permintaan

Header asli pada 23 Desember 2026:

```text
ratelimit-limit: 60
ratelimit-remaining: 19
ratelimit-policy: "sustained";q=60;w=60,"hourly";q=1000;w=3600,"daily";q=10000;w=86400
```

Artinya 60 permintaan per menit, 1.000 per jam, dan 10.000 per hari untuk satu kunci. Setelah batas menit terlewati, jawabannya HTTP 429 dengan `Retry-After: 60`. BPS dapat mengubah angka ini. Cara menanganinya ada di [aturan-umum.md](aturan-umum.md#batas-permintaan).

<a id="n48"></a>
### 48. Kabupaten/kota dengan kode lama dan kode baru

`var` 2824 (tingkat pengangguran terbuka menurut kabupaten/kota), tahun 2025, pada 23 Desember 2026:

```json
"vervar":[…,{"val":9171,"label":"Kota Sorong"},…,{"val":9271,"label":"Kota Sorong"},…]
"datacontent":{…,"917128245851250":10.35,…,"927128245851250":10.35,…}
```

Sesudah provinsi-provinsi baru dibentuk pada 2022, 26 kabupaten/kota di Papua mendapat kode baru. Tabel ini memuat angka 2025 yang sama
di bawah kedua kodenya, sehingga ada 540 baris untuk 514 kabupaten/kota. Jumlah, rata-rata, dan peringkat yang dihitung langsung
dari barisnya akan menghitung ke-26 wilayah itu dua kali. Tidak semua tabel seperti ini: `var` 621 hanya memuat satu baris untuk tiap
kabupaten/kota pada tahun 2026.

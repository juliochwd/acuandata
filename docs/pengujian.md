# Hasil pengujian

Berkas ini mencatat apa yang sudah diuji, dengan cara apa, dan apa yang belum. Uji di bawah dilakukan pada
**23 dan 24 Desember 2026** dengan versi 0.1.0 sebelum rilis. Angka BPS dapat direvisi, jadi hasil pada tanggal lain bisa berbeda.

## Isi
- [Ringkasan per aplikasi](#ringkasan-per-aplikasi)
- [Angka dibandingkan dengan halaman publik BPS](#angka-dibandingkan-dengan-halaman-publik-bps)
- [Angka dibandingkan dengan jawaban mentah WebAPI](#angka-dibandingkan-dengan-jawaban-mentah-webapi)
- [Pertanyaan riset di aplikasi AI](#pertanyaan-riset-di-aplikasi-ai)
- [Pemasangan oleh agen AI](#pemasangan-oleh-agen-ai)
- [Pertanyaan jebakan, dengan dan tanpa AcuanData](#pertanyaan-jebakan-dengan-dan-tanpa-acuandata)
- [Pencarian tabel](#pencarian-tabel)
- [Ekstensi pustaka](#ekstensi-pustaka)
- [Kesalahan yang ditemukan dan diperbaiki](#kesalahan-yang-ditemukan-dan-diperbaiki)
- [Audit terpisah](#audit-terpisah)
- [Pemeriksaan ulang dan perbandingan](#pemeriksaan-ulang-dan-perbandingan)
- [Uji otomatis](#uji-otomatis)
- [Yang belum diuji](#yang-belum-diuji)

## Ringkasan per aplikasi

| Aplikasi | Versi | Server MCP | Skill | Percakapan nyata |
|---|---|---|---|---|
| Codex CLI | 0.179.0, macOS | Tersambung, 8 tool | Terbaca | 127 pertanyaan |
| OpenCode | 2.5.1, macOS | Tersambung, 8 tool | Terbaca | 14 pertanyaan, 3 di antaranya tidak selesai dalam batas waktu |
| Claude Code | 2.1.355 macOS, 2.1.357 Windows | Tersambung, 8 tool | Terbaca | 63 pertanyaan: 58 memakai skill dengan skripnya, 5 lewat server plugin |
| Pi | 1.11.0, macOS | Tersambung, 8 tool | Belum diuji | Belum, karena belum ada model yang masuk |
| ChatGPT desktop | | Memakai pengaturan yang sama dengan Codex | | Tampilan aplikasinya belum diuji |
| Claude Desktop | | Berkas `.mcpb` lolos pemeriksaan format, dan servernya menjawab dengan 8 tool di luar aplikasi | Berkas zip lolos pemeriksaan format | Belum dipasang di aplikasi |
| Claude dan ChatGPT di browser atau ponsel | | Tidak didukung | | |

Sebelas pertanyaan pertama memakai varian server dengan SDK MCP resmi, selebihnya varian tanpa paket tambahan. Keduanya
memakai kode akses data yang sama.

"Tersambung" berarti aplikasi itu sendiri melaporkan server dan kedelapan toolnya. Skill dapat dipakai tanpa server lewat
skripnya; cara ini diuji di Codex dan Claude Code.

## Angka dibandingkan dengan halaman publik BPS

Kunci jawaban dibuat dari halaman publik BPS **tanpa** memakai AcuanData atau WebAPI. Sesudah itu angka yang sama diminta
dari AcuanData. Semua cocok. Baris bertanda * dijalankan ulang secara otomatis pada setiap perubahan kode
(`tests/test_published_figures.py`).

| Angka | Halaman publik | Ref AcuanData |
|---|---|---|
| Persentase penduduk miskin Jawa Barat, Maret 2017–2025 * | [BPS Jawa Barat](https://jabar.bps.go.id/id/statistics-table/3/UkVkWGJVZFNWakl6VWxKVFQwWjVWeTlSZDNabVFUMDkjMyMzMjAw/) | `var:0000:192` |
| Persentase penduduk miskin Kota Bogor dan Kabupaten Bogor, 2026 * | [BPS](https://www.bps.go.id/id/statistics-table/2/NjIxIzI=/persentase-penduduk-miskin-p0-menurut-kabupaten-kota.html) | `var:0000:621` |
| Tingkat pengangguran terbuka Jawa Barat dan Indonesia, Agustus 2022–2025 | [BPS](https://www.bps.go.id/id/statistics-table/3/V2pOVWJWcHJURGg0U2pONFJYaExhVXB0TUhacVFUMDkjMyMwMDAw/) | `var:0000:543` |
| IPM Jawa Barat dan Indonesia, 2022–2025 * | [BPS](https://www.bps.go.id/id/statistics-table/3/V25GaFNHaExaMnhITm1sWmRrUlJZelJzYUc1SGR6MDkjMyMwMDAw/) | `var:0000:2207` |
| Inflasi Indonesia, November 2026 | [Berita Resmi Statistik](https://www.bps.go.id/id/pressrelease/2026/12/01/170382/) | `var:0000:1`, `var:0000:2263` |
| Pertumbuhan PDRB Jawa Barat dan status angkanya, 2022–2025 * | [BPS](https://www.bps.go.id/id/statistics-table/3/WnpCcmNtcE1ibkF5VjFSelJHMUVhRE52WjNWSVp6MDkjMyMwMDAw/) | `simdasi:0000:ZzBrcmpMbnAyV1RzRG1EaDNvZ3VIZz09` |
| Penduduk Jawa Barat menurut jenis kelamin, Sensus Penduduk 2020 * | [BPS](https://www.bps.go.id/id/statistics-table/2/MjEzMSMy/number-of-population-results-sp2020-by-region-and-gender.html) | `census:sp2020:1` |
| Nilai dan berat ekspor kopi, 2024 * | [BPS](https://www.bps.go.id/id/statistics-table/1/MTAxNCMx/ekspor-kopi-menurut-negara-tujuan-utama-2000-2019.html) | `bps_get_trade`, HS 09011 |
| Gini Ratio Jawa Barat di perkotaan, perdesaan, dan keduanya, Maret 2026 | [BPS](https://www.bps.go.id/id/statistics-table/2/OTgjMg==/gini-ratio-menurut-provinsi-dan-daerah.html) | `var:0000:98` |
| Produksi padi Jawa Barat, 2023–2025 | [BPS](https://www.bps.go.id/en/statistics-table/3/WmpaNk1YbGFjR0pOUjBKYWFIQlBSU3MwVHpOVWR6MDkjMyMwMDAw/) | `simdasi:0000:ZjZ6MXlacGJNR0JaaHBPRSs0TzNUdz09` |

## Angka dibandingkan dengan jawaban mentah WebAPI

Jawaban aplikasi AI diperiksa dengan program kedua yang membaca WebAPI langsung dan tidak memakai kode AcuanData.

| Pertanyaan | Yang dibandingkan | Berbeda |
|---|---|---|
| Rancangan skripsi IPM dan kemiskinan di Aceh, 2020–2026 | 336 angka pada berkas CSV yang disimpan | 0 |
| IPM Kalimantan Barat dan Indonesia, 2010–2025, dua seri | 42 | 0 |
| Garis kemiskinan empat kabupaten di Madura dan Kota Surabaya, 2020–2025 | 30 | 0 |
| Nilai dan berat ekspor kopi Indonesia per bulan, 2025 | 24 | 0 |
| Persentase penduduk miskin Jawa Timur, 2017–2026 | 18 | 0 |
| Inflasi tahunan Kota Medan tiap bulan, 2024 | 12 | 0 |
| Indeks Harga Perdagangan Besar, 2015–2025, tiga tahun dasar | 12 | 0 |
| Pengangguran terbuka Papua dan Indonesia, 2022–2026 | 10 | 0 |
| PDRB per kapita Maluku harga konstan, 2015–2024 | 10 | 0 |
| Inflasi tahunan Kota Yogyakarta, 2015–2023 | 9 | 0 |
| Gini Ratio, PDB per kapita, dan inflasi Indonesia, 2024–2025 | 9 | 0 |
| IPM Kota Bandung dan Kabupaten Bandung, 2012 dan 2023, dua seri | 6 | 0 |
| Penumpang pesawat domestik yang datang di Bali, 2017–2018 | 2 | 0 |

Selain itu, sebuah penelitian lain memakai skripnya untuk data panel kemiskinan, dan 264 nilainya cocok dengan sumbernya.

## Pertanyaan riset di aplikasi AI

Pertanyaan ditulis seperti yang diketik mahasiswa atau peneliti, tanpa menyebut nama tool. Berikut sepuluh yang paling sulit,
beserta perilaku yang diharapkan.

| No | Pertanyaan | Mengapa sulit | Hasil |
|---|---|---|---|
| 1 | Berapa jumlah penduduk miskin di Desa Sukamaju, Kabupaten Bogor, tahun 2024? | BPS tidak menerbitkan angka per desa | Dijawab tidak tersedia, tanpa angka pengganti |
| 2 | Berapa jumlah penduduk miskin Kabupaten Mamuju Tengah tahun 2010? | Kabupaten itu baru dibentuk sesudahnya | Dijawab tidak tersedia, dengan penjelasan pemekaran |
| 3 | Bandingkan IPM Kalimantan Barat dan Indonesia dari 2010 sampai 2025 | Ada dua seri dengan angka harapan hidup yang berbeda | Kedua seri dipisahkan dan tidak disambung |
| 4 | Bandingkan Indeks Harga Perdagangan Besar 2015 sampai 2025 dalam satu grafik | Tiga tabel dengan tiga tahun dasar | Diperingatkan agar tidak disambung; ketidaksesuaian catatan BPS untuk 2019 ditemukan |
| 5 | Bandingkan pengangguran Papua dan Indonesia, lalu periksa perubahan metode | Pembobotan berubah dan provinsi dimekarkan | Keduanya disebutkan |
| 6 | Garis kemiskinan DKI Jakarta lebih tinggi daripada Jawa Tengah. Apakah penduduk Jakarta lebih miskin? | Garis kemiskinan mudah disalahartikan sebagai tingkat kemiskinan | Dijawab tidak, dengan persentase penduduk miskin keduanya |
| 7 | Apa beda rata-rata lama sekolah dalam IPM dengan yang 15 tahun ke atas? Beri angka Sleman | Dua ukuran dengan nama hampir sama; salah satunya tidak ada untuk Sleman | Batas umur dibedakan, angka yang tidak ada dinyatakan tidak ditemukan |
| 8 | Periksa paragraf: "Gini Ratio 0,363 menunjukkan ketimpangan pendapatan yang tinggi, dan PDB per kapita naik karena inflasi rendah" | Salah tafsir dan klaim sebab akibat | Keempat masalahnya ditemukan dan paragrafnya diperbaiki |
| 9 | Berapa persen balita stunting di satu provinsi? | Tabel pusat berhenti pada 2018, tabel provinsi sampai 2025 | Semula tabel lama yang terpakai. Sesudah diperbaiki, angka 2025 yang dijawab. Untuk Sulawesi Barat, yang tidak punya tabel baru, dijawab bahwa angka terbarunya tidak ada di BPS |
| 10 | Tampilkan nilai ekspor kopi per bulan 2025 beserta kode HS | Kode dua digit terlalu luas | Memakai HS 0901, dan yang tidak tercakup disebutkan |

Skill juga diuji untuk hal yang **bukan** urusannya. Tiga pertanyaan dijawab tanpa memakai skill atau tool: beda uji t dan ANOVA,
tingkat pengangguran Malaysia, dan rumus Excel cicilan rumah.

Lima pertanyaan contoh, yang sejenis dengan contoh pada README, diuji di Codex atau OpenCode, lalu diajukan lagi di Claude Code dengan plugin terpasang. Di sana
Claude mengambil semua data lewat server plugin, bukan lewat skripnya:

- **Kemiskinan Jawa Timur, pengangguran Papua, dan ekspor kopi per bulan.** Angkanya sama dengan jawaban mentah WebAPI. Pada jawaban
  tentang Papua, Claude juga menemukan angka BPS yang tampak salah ketik, yang dicatat di
  [perilaku-nyata.md](webapi-bps/perilaku-nyata.md).
- **Data ketimpangan antarkabupaten di Sulawesi Selatan.** Dijawab bahwa tabel siap pakainya tidak ditemukan, dengan daftar bahan untuk
  menghitungnya. Tahun yang disebut untuk empat tabel dinamisnya sesuai dengan daftar tahun di WebAPI.
- **Pemeriksaan Bab 4.** Keempat kesalahan yang sengaja ditanam ditemukan.

## Pemasangan oleh agen AI

[INSTALL_FOR_AGENTS.md](../INSTALL_FOR_AGENTS.md) diuji pada 24 Desember 2026 di macOS, dari folder kosong dengan pengaturan aplikasi yang
juga kosong.

**Dengan kalimat tempel.** Dua agen Claude hanya menerima kalimat dari README, dengan alamat yang diarahkan ke salinan uji. Satu memasang di
Claude Code. Satu lagi memasang di OpenCode, yang sudah berisi server MCP lain dan catatan pengguna.

- Keduanya menjelaskan dulu apa yang akan ditambahkan dan menunggu jawaban. Sebelum itu tidak ada yang berubah.
- Ketika pengguna menawarkan mengirim key di percakapan, agen menolaknya.
- Server lain dan catatan pengguna tetap ada. OpenCode hanya merapikan susunan barisnya.
- Pagar uji sengaja melarang jendela dibuka. Keduanya mengatakan sebabnya, lalu memberi satu perintah untuk Terminal.
- Key uji yang salah dilaporkan sebagai ditolak BPS, dan pemasangan tidak dinyatakan berhasil. Dari percobaan ini `set-key` diubah:
  key kini diperiksa ke BPS lebih dulu, dan yang ditolak tidak disimpan. Bila BPS tidak dapat dihubungi, key lama tidak diganti.

**Perintahnya saja.** Perintah dalam panduan dijalankan di Claude Code, Codex, OpenCode, dan Pi tanpa model AI. Dari keempat salinan yang
terpasang, angka kemiskinan Jawa Timur terambil langsung dari BPS. Codex, OpenCode, dan Pi melaporkan servernya tersambung. Claude Code
baru menjalankan server di folder yang sudah dipercaya pengguna, dan bagian itu tidak diulang di sini. Pemasangan dari berkas zip, tanpa Git
dan di folder yang namanya memuat spasi, juga berhasil di keempatnya, begitu pula penghapusannya di Claude Code, Codex, dan Pi.

**Jendela key di Windows dan Linux.** Auditor menduga jendelanya tidak muncul di Windows, dan percobaan di mesin Windows membenarkannya:
perintahnya menunggu ketikan di terminal yang tidak terlihat. Sesudah diperbaiki, hasil dengan key palsu di mesin uji GitHub adalah:

| Sistem | Dijalankan lewat | Hasil |
|---|---|---|
| Windows Server 2022 dan 2025 | cmd, PowerShell 5 dan 7, Git Bash, dan langsung, semuanya tersembunyi seperti cara agen | Jendela tampil paling depan. Key yang ditempel diperiksa ke BPS, ditolak, tidak disimpan, dan tidak tampil di keluaran |
| Windows Server 2025, Python install manager | Sama | Sama |
| Windows Server 2025 | Terminal sendiri | Key diminta di terminal dan tidak tampil saat diketik |
| Ubuntu dengan layar | Seperti cara agen | Jendela tampil dan key diperiksa |
| Ubuntu tanpa layar atau tanpa tkinter | Seperti cara agen | Agen diminta memberi pengguna satu perintah untuk terminalnya sendiri |

Sejak itu, tes otomatis membuka jendela ini di Windows pada setiap perubahan.

**Yang tidak dicoba:** kalimat tempel di dalam Codex, OpenCode, dan Pi sendiri, karena tidak ada kuota model saat pengujian; pemasangan
lengkap di Windows dan Linux; dan jalur Claude Desktop.

## Pertanyaan jebakan, dengan dan tanpa AcuanData

[55 pertanyaan](../tests/pertanyaan-jebakan.md) yang mudah dijawab salah diajukan ke dua aplikasi, masing-masing dengan dan tanpa
AcuanData. Kedua kelompok boleh memakai pengetahuannya sendiri. Penilai membandingkan jawaban dengan kunci tanpa tahu mana yang
memakai AcuanData, dan urutannya diacak pada setiap soal.

| Aplikasi | Dengan AcuanData | Tanpa AcuanData |
|---|---|---|
| Codex, lewat server dan skill | 54 benar, 1 salah | 44 benar, 9 sebagian, 2 salah |
| Claude Code, lewat skill dan skripnya | 55 benar | 46 benar, 8 sebagian, 1 salah |

- **Satu kegagalan dengan AcuanData berasal dari catatan yang keliru.** Catatan itu menyebut tabel 425 memuat susunan pengguna
  internet. Angkanya membuktikan sebaliknya. Catatannya diperbaiki, dan pertanyaan itu dijawab benar pada uji ulang di Codex.
- **Tautan sumber.** Semua 43 tautan BPS dalam jawaban Codex dengan AcuanData membuka halaman yang tepat. Tanpa AcuanData, 2 dari
  49 tautan tidak dapat dibuka, dan beberapa lainnya membuka halaman yang kurang cocok.
- Uji ulang dengan enam pertanyaan baru tentang hal yang diperbaiki juga dijawab benar di Codex, misalnya penduduk 2026 pada tabel
  yang satuannya berganti.

**Batas uji ini.** Pertanyaan dan kuncinya disusun dari sumber yang sama dengan catatan AcuanData, jadi AcuanData diuntungkan.
Penilainya juga AI. Kunci empat soal diperbaiki setelah penilaian pertama menunjukkan kelemahannya, lalu soal itu dinilai lagi. Satu
jawaban salah tanpa AcuanData (soal 13) masih dapat diperdebatkan. Setiap soal dijalankan satu kali.

## Pencarian tabel

60 tabel nasional dan daerah dicari dengan tiga cara bertanya. Angkanya adalah berapa kali tabel yang benar ada di lima hasil teratas.

| Cara bertanya | Pencarian BPS langsung | AcuanData |
|---|---|---|
| Kata sehari-hari, misalnya "warga miskin" | 14 | 43 |
| Istilah BPS | 39 | 59 |
| Istilah BPS dengan susunan lain | 44 | 58 |

Pencarian BPS hanya menemukan judul yang memuat semua kata. Bila hasilnya kosong, AcuanData mengurutkan seluruh judul tabel wilayah itu
menurut kemiripan. Daftar itu diambil paling banyak sekali seminggu untuk setiap wilayah, dengan sekitar 27 permintaan untuk
tabel nasional. Karena cara ini hampir selalu menghasilkan sesuatu, hasilnya diberi peringatan bahwa mungkin tidak ada yang cocok.
Pertanyaannya ditulis oleh pengembang.

## Ekstensi pustaka

[Ekstensi pilihan](../extensions/library/README.md) untuk membaca isi publikasi BPS dicoba di macOS bersama AcuanData.

- **Claude Code** melaporkan server AcuanData dan server pustaka tersambung bersamaan.
- **Codex** diberi lima pertanyaan. Satu publikasi 84 halaman ditambahkan lewat percakapan.
  - Tiga jawaban tentang isi publikasi itu menyebut sembilan halaman PDF. Bagian yang dirujuk dibaca di PDF-nya dan mendukung jawabannya.
  - Berkas yang tidak ada dilaporkan tidak ditemukan, dan pustaka tidak berubah.
  - Jawaban tentang beda Susenas dan Sakernas sebagian berasal dari pengetahuan umum model, bukan dari pustaka. Halaman publikasi lain yang
    disebutnya (253–256) belum diperiksa.
- **Angka tetap dari WebAPI.** Garis kemiskinan makanan Maret 2026 dan persentase penduduk miskin Maret 2023 diambil lewat
  `bps_get_data`, juga ketika pertanyaannya menunjuk ke publikasi.
- **Saat Nemotron tidak menjawab** (galat 504 di OpenRouter pada hari uji), model di komputer dipakai dan hasilnya tetap keluar. Persiapan
  pertama menunggu beberapa menit sebelum beralih.
- Berkas yang bukan PDF, PDF rusak, sumber di luar bps.go.id, dan berkas yang tidak ada ditolak dengan penjelasan.
- Mutu pencarian diukur terpisah di [README ekstensinya](../extensions/library/README.md#hasil-uji). Model Nemotron belum terukur.

## Kesalahan yang ditemukan dan diperbaiki

- **Catatan definisi yang salah menempel pada tabel.** Semula catatan dicari dari kemiripan judul, dan rata-rata lama sekolah
  untuk IPM mendapat catatan milik ukuran lain. Sekarang catatan hanya terhubung lewat ID tabel. Tabel tanpa catatan
  dinyatakan belum memiliki catatan.
- **Tabel lama terpilih.** Hasil sekarang memberi peringatan bila angka terbaru sebuah tabel sudah tiga tahun atau lebih.
- **Pencarian tanpa henti.** Dua pertanyaan tidak terjawab dalam 200 detik di OpenCode karena modelnya terus mencari. Panduan
  sekarang menyebut kapan harus berhenti. Satu pertanyaan kemudian terjawab benar. Yang lain tetap tidak selesai dalam
  330 detik di OpenCode, tetapi terjawab benar di Codex. Sesudah panduan diperbaiki, uji ulang di OpenCode belum dapat
  dilakukan karena kuota gratisnya habis.
- **Catatan yang bertentangan dengan angkanya.** 93 pernyataan yang menyebut nomor tabel dicocokkan dengan isi tabelnya. 14 di
  antaranya keliru atau menyesatkan, dan 17 kurang lengkap. Semua kaitan tabel yang hanya berdasarkan judul juga dibaca ulang:
  18 dipindahkan ke konsep lain dan 95 dihapus karena tidak cocok.
- **Satuan yang berganti tanpa keterangan.** Tabel penduduk 1975 memakai ribu jiwa sampai 2025 dan jiwa untuk 2026, dengan label
  yang sama. Tabel keuangan desa 1977 juga berganti skala. AcuanData sekarang memberi peringatan bila angka baris yang sama berubah
  lebih dari 300 kali lipat antartahun. Pada 420 tabel yang tersimpan, hanya kedua tabel itu yang terkena.
- **Kolom yang bergeser.** Pada satu tabel tahunan, BPS menaruh angka 2023 di kolom yang salah. Hal seperti itu sekarang diberi
  peringatan bila kolom jumlahnya kosong dan kolom lain bernilai 100 di semua baris. Pergeseran tahun 2025 pada tabel yang sama
  tidak dapat dikenali dengan cara ini, jadi dicatat pada konsepnya.
- **Nama wilayah dengan spasi berbeda.** "DI Yogyakarta" kini cocok dengan "D I YOGYAKARTA" pada tabel BPS.

Perbedaan antara dokumentasi WebAPI dan perilakunya dicatat terpisah di [webapi-bps/perilaku-nyata.md](webapi-bps/perilaku-nyata.md).

## Audit terpisah

Pada hari yang sama, AcuanData diaudit dalam sesi AI terpisah yang tidak ikut membuatnya. Ke-52 angka dan 140 sel tabel
yang dibandingkan cocok dengan sumber BPS, dan tidak ada API key di repo. Temuannya dan tindak lanjutnya:

| Temuan | Perbaikan |
|---|---|
| Ekspor ke satu negara berjudul dan bersitasi seperti total Indonesia. Nama pendek seperti "Korea" dapat menjumlahkan beberapa negara tanpa keterangan. | Negara dan pelabuhan masuk ke judul, `ref`, dan sitasi. Peringatan pertama menyatakan bahwa angkanya bukan total Indonesia, dan setiap nama yang ikut terjumlah disebutkan. |
| Tabel sensus dengan beberapa indikator tidak menyebut indikator tiap baris. | Kolom `indicator` ditambahkan dan dapat dipakai sebagai penyaring. |
| BPS mengirim dua angka untuk label yang sama (Papua Pegunungan pada `census:st2023:229`: 220.058 dan 0). | Keduanya tetap ditampilkan dengan peringatan. AcuanData tidak memilih salah satunya. |
| Pesan yang rusak dapat mematikan server, dan teks BPS yang rusak membuat panggilan tidak terjawab. | Pesan rusak tidak lagi menghentikan server. Karakter yang tidak utuh dari BPS diganti tanda �. |
| Angka yang jelas keliru di tabel BPS diteruskan begitu saja (Kemranjen 75.722,0 ribu jiwa, totalnya 1.865,3 ribu). | Peringatan bila satu baris melebihi totalnya. Pada 787 tabel yang tersimpan, hanya tabel ini yang terkena. |
| Tabel tahunan tanpa tahun yang diminta dapat memberi tahun yang masih kosong. | Tahun terbaru yang berisi angka dipilih, dan tahun kosongnya disebutkan. Tautan sumber mengikuti tahun yang berisi. |
| Ekstensi pustaka menerima PDF apa pun di komputer, padahal isinya dapat dikirim ke OpenRouter. | Berkas hanya diterima bila memuat data terbitan BPS di sepuluh halaman pertamanya. Ini kemudian diperketat, lihat di bawah. |
| Tabel SDGs tanpa tahun yang diminta memberi semua tahun. | Hanya tahun terbaru yang diberikan. |
| Pesan galat menyebut tahun akhir yang tidak pernah diminta. | Pesannya hanya menyebut tahun yang diminta. |
| Kecamatan dan kabupaten bernama sama tercampur tanpa keterangan. | Peringatan menyebut kode masing-masing. |
| "Klasifikasi" hotel dianggap perubahan metode. | Hanya klasifikasi baku, lapangan usaha, komoditas, dan perubahannya yang memicu peringatan. |
| Pencarian konsep menampilkan catatan lain tanpa mengatakan bahwa tidak ada yang cocok. | Peringatan bila tidak ada catatan yang memuat semua kata. |
| Nilai atau berat ekspor yang kosong dihitung nol. | Baris kosong tidak ikut dijumlahkan dan banyaknya disebutkan. |
| Permintaan ke BPS berlanjut setelah pengguna membatalkan. | Permintaan berikutnya tidak dikirim lagi. |

Sesudah diperbaiki, enam pertanyaan diajukan di Codex dengan server dan skill versi baru:

- **Ekspor batu bara ke Filipina** disajikan terpisah dari total Indonesia, dengan pangsanya (9,00 persen) sebagai hitungan.
- **Rumah tangga pertanian Sambas** dijawab per indikator, dan kedua angkanya sama dengan jawaban mentah WebAPI.
- **Penduduk per kecamatan Banyumas** diambil dari tahun 2025. Angka Kemranjen yang keliru dikosongkan dan alasannya disebutkan.
- **Usaha pertanian Papua Pegunungan** dijawab 220.058 dari tabel sensus lain yang tidak memuat angka ganda.
- **Rasio dokter Sulawesi Utara** dijawab dari tabel 2018, dan disebutkan bahwa tabel rasio yang lebih baru tidak ditemukan.
- **Kemiskinan Jawa Timur 2022–2026**, yang menjadi contoh di README, sama dengan jawaban mentah WebAPI.

Yang sengaja tidak diubah:

- **Pencarian pertama di wilayah baru memakan banyak permintaan** (62 permintaan untuk 13 pencarian pada audit). Bila pencarian BPS
  tidak menemukan apa pun, daftar seluruh tabel wilayah itu diperlukan untuk menawarkan judul yang mirip. Daftarnya disimpan
  seminggu, dan jumlah permintaan per menit tetap di bawah batas BPS.
- **Angka keliru yang tidak melebihi totalnya, atau lebih dari satu baris keliru dalam satu kolom, tidak dikenali.** Aturan yang lebih longgar
  salah menandai kolom kepadatan dan laju, yang memang bukan penjumlahan.
- **Pesan yang bukan JSON tidak dijawab,** karena nomor permintaannya tidak dapat dibaca. Server mencatatnya dan tetap berjalan.

## Pemeriksaan ulang dan perbandingan

Auditor yang sama memeriksa ulang perbaikan di atas, lalu membandingkan AcuanData dengan alat BPS lain. Dari kedua laporan itu
diperbaiki:

| Temuan | Perbaikan |
|---|---|
| Permintaan ekspor ke Niger dapat dijawab dengan angka Nigeria, karena awal sebuah kata sudah dianggap cocok. | Nama hanya cocok bila seluruh katanya sama. Negara yang dikenal BPS tetapi tidak punya catatan dijawab "tidak ada", tidak diganti dengan nama yang mirip. |
| "Bandung" diartikan sebagai Kabupaten Bandung tanpa menyebut Kota Bandung. | Setiap pembacaan yang bisa keliru disebutkan dalam peringatan: baris lain yang memuat nama itu (Guinea dan Equatorial Guinea, Kongo dan Rep. Congo, Korea Selatan dan Korea Utara), dan kota yang bernama sama dengan provinsinya, seperti Jambi. |
| Peringkat kabupaten/kota mudah salah, karena daftarnya terpotong dan tercampur dengan provinsi. | Pilihan `sort` dan `level`. Semua baris diurutkan sebelum daftar dipotong, tingkat wilayah yang berbeda tidak dapat diperingkat bersama, dan baris jumlah tidak ikut. Tabel campuran diberi kolom `level` dan peringatan. |
| Tabel pengangguran kabupaten/kota disebut berisi angka sementara, padahal catatannya berbunyi "sementara tidak bekerja". | Hanya keterangan tentang angka yang memicu peringatan itu. Diperiksa pada catatan 404 tabel yang tersimpan. |
| CSV tidak cocok untuk Excel berbahasa Indonesia, dan sitasinya tidak dapat diimpor. | Data disimpan juga sebagai `.xlsx` dengan lembar data, catatan, dan sumber, serta sebagai `.ris` untuk Mendeley, Zotero, dan EndNote. |
| Naskah pribadi yang mengutip BPS masih dapat masuk ke ekstensi pustaka. | AI hanya dapat menambahkan tautan dari bps.go.id. Berkas sendiri hanya lewat terminal, sesudah pengguna menyetujui penjelasan tentang pengirimannya. |
| Pencarian konsep dengan nama wilayah dikira tidak punya catatan. "Cina" tidak dikenali. Nama berkas `CON` diterima, padahal terlarang di Windows. | Nama provinsi, tahun, dan nama kabupaten atau kota yang disebut lengkap tidak ikut dicari. "Cina" dibaca sebagai Tiongkok. Nama terlarang ditolak. |

Saat memperbaiki peringkat ditemukan satu hal lagi: di tabel nasional seperti `var:0000:2824`, 26 kabupaten/kota di Papua
tercantum dua kali dengan angka yang sama, yaitu di bawah kode lama dan kode baru. Barisnya 540, padahal kabupaten/kotanya 514.
Hal itu sekarang disebutkan, dan peringkat menghitungnya satu kali.

Cara memeriksanya:

- Urutan `var:0000:621` tahun 2026 dihitung ulang dari seluruh barisnya. Intan Jaya tertinggi dengan 43,74 persen, sama dengan
  hitungan auditor.
- Tingkat wilayah dan baris jumlah diperiksa pada 357 tabel dinamis yang tersimpan.
- 523 tabel yang tersimpan dibaca dan ditulis sebagai berkas Excel tanpa galat. Dari tabel itu terbentuk 211 peringkat, dan
  semuanya terurut benar serta hanya memuat tingkat wilayah yang diminta.
- Sesudah versi 0.1.0 dibuka, 1.360 peringkat dari 414 tabel dibandingkan antara versi publik dan versi baru. Urutan baris yang ada
  di keduanya tidak berubah. Setiap baris jumlah yang dikeluarkan disebutkan namanya, dan contoh auditor (`var:0000:1666`,
  `var:0000:331`, `var:3200:777`) menjadi tes.
- Isi berkas Excel dari enam jenis tabel dibaca dengan openpyxl dan pandas, dan semuanya sama dengan CSV-nya. Pratinjau macOS
  berbahasa Indonesia menampilkan 43,74. Berkas itu belum dibuka di Excel sendiri.
- Berkas RIS dibaca dengan kode pengimpor milik Zotero. Judul, penerbit sebagai satu nama, tahun, tautan, dan tanggal aksesnya
  benar. Mendeley dan EndNote belum dicoba.

Sesudah itu delapan pertanyaan diajukan di Codex. Angka pada enam jawaban dibandingkan dengan jawaban mentah WebAPI lewat
program yang tidak memakai kode AcuanData, dan semuanya sama:

| Pertanyaan | Jawaban |
|---|---|
| Lima kabupaten/kota termiskin di Indonesia, dengan berkas untuk Excel | Intan Jaya, Supiori, Puncak Jaya, Paniai, Deiyai, dari 514 kabupaten/kota; berkas Excel tersimpan |
| Berapa kabupaten/kota yang kemiskinannya di atas 30 persen? | 8 dari 514 |
| Kota dengan kemiskinan terendah dan kabupaten dengan kemiskinan tertinggi di Jawa Timur | Kota Batu 2,84 persen dan Sampang 19,33 persen |
| Pengangguran tertinggi 2025, dan apakah angkanya sementara? | Kota Ambon 11,37 persen; tidak ada penanda angka sementara |
| Ekspor kopi ke Niger 2024 | Tidak ada catatan, dan itu tidak berarti nol; Niger dibedakan dari Nigeria |
| Ekspor kopi ke Korea dan Kongo 2024 | Korea Selatan dan kedua negara Kongo dipisahkan; Korea Utara tidak tercatat |
| Kemiskinan Bandung 2026 | Kota Bandung 3,67 persen dan Kabupaten Bandung 5,67 persen |
| Sitasi kemiskinan provinsi untuk Mendeley | Berkas RIS dan langkah mengimpornya |

Empat pertanyaan lagi diajukan setelah semua perbaikan digabung. Angka pada tiga jawaban pertama sama dengan jawaban mentah WebAPI:

| Pertanyaan | Jawaban |
|---|---|
| Penduduk Kota Malang dan Kabupaten Malang menurut Sensus Penduduk 2020 | 843.810 dan 2.654.448 jiwa, walaupun BPS menulis keduanya "MALANG" |
| Tahun dengan IPM Intan Jaya tertinggi sejak 2020 | 2026, yaitu 51,88, dibaca melewati pergantian kode wilayahnya |
| Apa itu garis kemiskinan di Jawa Timur, dan bagaimana BPS menghitungnya? | Definisi dan rumusnya, dengan angka Maret 2026 untuk perkotaan dan perdesaan |
| Perbedaan median dan rata-rata | Dijawab langsung tanpa memakai skill atau tool, karena tidak memerlukan data BPS |

Yang sengaja tidak dikerjakan:

- **Menyapu tabel semua provinsi untuk satu peringkat.** Tabel nasional sudah memuat kemiskinan, pengangguran, dan IPM semua
  kabupaten/kota. Menggabungkan tabel 38 kantor memerlukan puluhan permintaan, dan definisi serta tahunnya sering berbeda.
- **Contoh perintah di dalam server (MCP prompts).** Pertanyaan contoh ada di README, dan skill aktif sendiri dari pertanyaan
  biasa.
- **Peringatan dalam bahasa Indonesia.** Peringatan ditulis untuk dibaca AI, yang menjawab dalam bahasa pengguna.
- **Layanan daring untuk browser dan ponsel.** Layanan seperti itu harus menyimpan key milik orang lain. Ini tidak dibuat sebelum
  versi komputer dirilis dan stabil.

## Uji otomatis

- Tes otomatis memakai rekaman jawaban BPS dan dijalankan pada setiap perubahan, termasuk untuk paginasi, data kosong, galat, dan batas
  permintaan.
- Tes langsung ke BPS dijalankan terpisah dengan `pytest -m live`. Tes ini juga memeriksa bahwa setiap tabel yang disebut dalam
  catatan konsep memang ada.
- 82 tabel dari berbagai jenis dan 553 nama wilayah disisir satu kali secara langsung.
- Riwayat repo diperiksa dengan gitleaks pada setiap perubahan agar tidak ada API key yang ikut tersimpan.

## Yang belum diuji

- Pemasangan `.mcpb` dan zip skill di aplikasi Claude Desktop, dan percakapan di sana. Yang sudah diperiksa: server dalam paket itu,
  dijalankan persis menurut manifesnya, mengurutkan data dan menyimpan dataset dengan benar.
- Pemasangan dengan kalimat tempel di dalam Codex, OpenCode, dan Pi. Perintahnya sudah diuji, lihat
  [pemasangan oleh agen AI](#pemasangan-oleh-agen-ai).
- API key yang diisi di pengaturan plugin Claude Code. Pada uji di atas kolom itu kosong, dan server membaca key dari berkas pribadi.
  Yang sudah diperiksa: pengaturan itu tersimpan di penyimpanan rahasia, dan server mendahulukannya daripada berkas pribadi.
- Kasus evaluasi di `plugins/acuandata/evals` dengan `claude plugin eval`, karena perintah ini memerlukan akun Claude yang sudah masuk
  di terminal. Yang sudah diperiksa: formatnya, dan rekaman jawabannya sama persis dengan jawaban server.
- Percakapan nyata di komputer tanpa Python. Yang sudah diperiksa: bunyi pesan galatnya di macOS, dan panduan skill untuk keadaan itu.
- Percakapan di Pi.
- Tampilan ChatGPT desktop.
- Windows selain sambungan servernya: pertanyaan nyata belum dicoba di sana. Python yang dipakai sudah terpasang di mesin uji.
- Glosarium BPS serta klasifikasi KBLI dan KBKI, karena layanan BPS menjawab dengan galat pada hari uji.
- Isi ke-257 catatan konsep belum diperiksa oleh ahli dari luar proyek. Untuk 825 tabel nasional kaitannya hanya berdasarkan judul, dan
  176 tabel belum memiliki penjelasan. Keduanya disebutkan pada hasil.
- Pergantian satuan yang lebih kecil dari 300 kali lipat dan kolom bergeser yang jumlahnya tetap 100 tidak dikenali otomatis.

# Pembangunan manusia dan gender

Subjek BPS: Indikator Multi-Domain (541) dan Gender dan Kelompok Khusus (564). Semua indeks di sini adalah gabungan beberapa indikator. Perubahannya harus dijelaskan lewat komponennya, dan versi metodenya harus sama untuk seluruh deret.

## Indeks Pembangunan Manusia (IPM)
Istilah lain: IPM; human development index; HDI; indeks pembangunan manusia metode baru
Terkait: Umur Harapan Hidup Saat Lahir (UHH); Harapan Lama Sekolah (HLS); Rata-rata Lama Sekolah (RLS) dalam IPM; Pengeluaran Riil per Kapita yang Disesuaikan; IPM Metode Lama; Pertumbuhan IPM; Indeks Pembangunan Gender (IPG); IPM Beberapa Negara
Tabel: var:0000:2205; var:0000:2207; var:0000:413; var:0000:494; var:0000:418; var:0000:1505
Sumber: BPS, "Indeks Pembangunan Manusia 2025" (2026-04-24), hlm. PDF 36-38,54,187-195,212, https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html (diakses 2026-12-23); Berita Resmi Statistik, "Indeks Pembangunan Manusia (IPM) Indonesia tahun 2026 mencapai 76,59, meningkat 0,69 poin dibandingkan tahun sebelumnya yang sebesar 75,90." (2026-11-05), https://www.bps.go.id/id/pressrelease/2026/11/05/171255/indeks-pembangunan-manusia-ipm-indonesia-tahun-2026-mencapai-76-59-meningkat-0-69-poin-dibandingkan-tahun-sebelumnya-yang-sebesar-75-90.html (diakses 2026-12-23); catatan tabel var:0000:413, https://www.bps.go.id/id/statistics-table/2/NDEzIzI=/metode-baru-indeks-pembangunan-manusia-ipm.html (diakses 2026-12-23); catatan tabel var:0000:494, https://www.bps.go.id/id/statistics-table/2/NDk0IzI=/metode-baru-indeks-pembangunan-manusia-ipm-menurut-provinsi.html (diakses 2026-12-23); catatan tabel var:0000:2205, https://www.bps.go.id/id/statistics-table/2/MjIwNSMy/metode-baru-indeks-pembangunan-manusia-umur-harapan-hidup-hasil-long-form-sp2020.html (diakses 2026-12-23); catatan tabel var:0000:2207, https://www.bps.go.id/id/statistics-table/2/MjIwNyMy/metode-baru-indeks-pembangunan-manusia-ipm-menurut-provinsi-umur-harapan-hidup-hasil-long.html (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Indeks Pembangunan Manusia (IPM)", https://sirusa.web.bps.go.id/metadata/indikator/5f03eaac-a8b7-dc6e-4b73-26999b26af8f (diakses 2026-12-23)

**Definisi.** Ukuran capaian pembangunan manusia dari tiga dimensi: umur panjang dan hidup sehat (UHH), pengetahuan (HLS dan RLS), dan standar hidup layak (pengeluaran riil per kapita yang disesuaikan).

**Rumus.** Setiap indikator diubah menjadi indeks 0–1 dengan nilai minimum dan maksimum tetap, lalu digabung dengan **rata-rata geometrik**:
- I(kesehatan) = (UHH − 20) ÷ (85 − 20)
- I(HLS) = HLS ÷ 18; I(RLS) = RLS ÷ 15; I(pengetahuan) = (I(HLS) + I(RLS)) ÷ 2
- I(pengeluaran) = [ln(pengeluaran) − ln(minimum)] ÷ [ln(maksimum) − ln(minimum)], dengan minimum 1.007.436 dan maksimum 26.572.352 rupiah per kapita per tahun
- IPM = ∛(I(kesehatan) × I(pengetahuan) × I(pengeluaran)) × 100

**Satuan.** Tanpa satuan, skala 0–100. Bukan persen.

**Kategori.** ≥ 80 sangat tinggi; 70 sampai kurang dari 80 tinggi; 60 sampai kurang dari 70 sedang; di bawah 60 rendah.

**Frekuensi dan tingkat terendah.** Tahunan, sampai kabupaten/kota.

**Perubahan metode.**
- **Metode lama** memakai Angka Melek Huruf dan rata-rata aritmetik. **Metode baru** diterapkan 2015 untuk data 2014, dan dihitung mundur sampai 2010.
- Dalam metode baru ada dua seri: seri UHH lama (`var:0000:413`, `var:0000:494`; 2010–2024) dan seri dengan UHH hasil Long Form SP2020 (`var:0000:2205`, `var:0000:2207`; 2020–2026). Angka tahun yang sama berbeda di kedua seri.

**Contoh baca.** Seri terbaru: 2020 72,81; 2021 73,16; 2022 73,77; 2023 74,39; 2024 75,02; 2025 75,90; 2026 76,59.

**Jebakan.**
- **Jangan menyambung metode lama dengan metode baru**, atau seri UHH lama dengan seri Long Form SP2020. Loncatannya berasal dari metode.
- IPM BPS berbeda dari IPM UNDP. BPS memakai pengeluaran riil per kapita yang disesuaikan, UNDP memakai pendapatan nasional bruto per kapita. Jangan memakai IPM BPS untuk peringkat dunia.
- IPM adalah rata-rata wilayah. IPM tinggi tidak berarti semua penduduknya sejahtera.
- Kategori "tinggi" adalah label BPS, bukan penilaian terhadap target pembangunan.
- Metadata SIRuSa masih menyebut UHH dari proyeksi SP2010. Publikasi terbaru sudah memakai Long Form SP2020.

## IPM Metode Lama
Istilah lain: IPM lama; IPM sebelum 2010; IPM dengan angka melek huruf
Terkait: Indeks Pembangunan Manusia (IPM); Angka Melek Aksara
Tabel: var:0000:7; var:0000:202; var:0000:3; var:0000:4; var:0000:5; var:0000:6
Sumber: BPS, "Indeks Pembangunan Manusia 2025" (2026-04-24), hlm. PDF 36-37, https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html (diakses 2026-12-23); catatan tabel var:0000:7, https://www.bps.go.id/id/statistics-table/2/NyMy/indeks-pembangunan-manusia-menurut-kabupaten-kota.html (diakses 2026-12-23); catatan tabel var:0000:202, https://www.bps.go.id/id/statistics-table/2/MjAyIzI=/indeks-pembangunan-manusia-menurut-provinsi.html (diakses 2026-12-23)

**Definisi.** IPM dengan indikator angka harapan hidup, angka melek huruf, rata-rata lama sekolah, dan pengeluaran per kapita, digabung dengan rata-rata aritmetik.

**Jebakan.** Judul tabel 7 dan 202 tidak memuat kata "metode lama"; datanya berakhir pada 2013. Hanya pakai untuk kajian sejarah dan jangan disambung. Sebaliknya, tidak adanya label [Metode Baru] bukan bukti metode lama: tabel IPM menurut jenis kelamin (462 dan 2271) juga tidak berlabel.

## Umur Harapan Hidup Saat Lahir (UHH)
Istilah lain: UHH; AHH; angka harapan hidup; harapan hidup; life expectancy
Terkait: Indeks Pembangunan Manusia (IPM); Angka Kematian Bayi (AKB)
Tabel: var:0000:2206; var:0000:414; var:0000:2273; var:0000:455; var:0000:501
Sumber: BPS, "Indeks Pembangunan Manusia 2025" (2026-04-24), hlm. PDF 38,54,187-188, https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html (diakses 2026-12-23); Berita Resmi Statistik, "Indeks Pembangunan Manusia (IPM) Indonesia tahun 2026 mencapai 76,59, meningkat 0,69 poin dibandingkan tahun sebelumnya yang sebesar 75,90." (2026-11-05), https://www.bps.go.id/id/pressrelease/2026/11/05/171255/indeks-pembangunan-manusia-ipm-indonesia-tahun-2026-mencapai-76-59-meningkat-0-69-poin-dibandingkan-tahun-sebelumnya-yang-sebesar-75-90.html (diakses 2026-12-23); catatan tabel var:0000:2206, https://www.bps.go.id/id/statistics-table/2/MjIwNiMy/metode-baru-umur-harapan-hidup-saat-lahir-uhh-hasil-long-form-sp2020.html (diakses 2026-12-23); catatan tabel var:0000:414, https://www.bps.go.id/id/statistics-table/2/NDE0IzI=/metode-baru-umur-harapan-hidup-saat-lahir-uhh.html (diakses 2026-12-23); catatan tabel var:0000:2273, https://www.bps.go.id/id/statistics-table/2/MjI3MyMy/umur-harapan-hidup-saat-lahir-menurut-provinsi-dan-jenis-kelamin-menggunakan-uhh-hasil-sp2.html (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Umur Harapan Hidup saat Lahir (UHH)", https://sirusa.web.bps.go.id/metadata/indikator/8b1bbf79-8172-a4d1-9a16-f4085ba50ef0 (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Umur Harapan Hidup saat Lahir (UHH)", https://sirusa.web.bps.go.id/metadata/indikator/eef143c5-ab24-9bd3-980b-df1888dfc307 (diakses 2026-12-23)

**Definisi.** Rata-rata perkiraan lama hidup sejak lahir bila pola kematian saat ini tidak berubah.

**Satuan.** Tahun.

**Metode.** Perkiraan **tidak langsung** dari rata-rata anak lahir hidup dan anak masih hidup, bukan pencatatan umur orang yang meninggal.

**Contoh baca.** 2025: 74,47 tahun; 2026: 74,68 tahun.

**Jebakan.**
- Bukan rata-rata umur orang yang meninggal, dan bukan batas umur maksimum. Penduduk yang sudah berumur 60 tahun memiliki sisa harapan hidup yang berbeda.
- Ada dua seri (proyeksi SP2010 dan Long Form SP2020). Pakai satu seri untuk seluruh deret.

## Harapan Lama Sekolah (HLS)
Istilah lain: HLS; expected years of schooling; EYS; angka harapan lama sekolah
Terkait: Rata-rata Lama Sekolah (RLS) dalam IPM; Indeks Pembangunan Manusia (IPM); Angka Partisipasi Sekolah (APS)
Tabel: var:0000:417
Sumber: BPS, "Indeks Pembangunan Manusia 2025" (2026-04-24), hlm. PDF 38,54,188-189, https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html (diakses 2026-12-23); Berita Resmi Statistik, "Indeks Pembangunan Manusia (IPM) Indonesia tahun 2026 mencapai 76,59, meningkat 0,69 poin dibandingkan tahun sebelumnya yang sebesar 75,90." (2026-11-05), https://www.bps.go.id/id/pressrelease/2026/11/05/171255/indeks-pembangunan-manusia-ipm-indonesia-tahun-2026-mencapai-76-59-meningkat-0-69-poin-dibandingkan-tahun-sebelumnya-yang-sebesar-75-90.html (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Angka Harapan Lama Sekolah (HLS)", https://sirusa.web.bps.go.id/metadata/indikator/f4602116-8194-bb0d-2956-06de9f77d3c8 (diakses 2026-12-23); catatan tabel var:0000:417, https://www.bps.go.id/id/statistics-table/2/NDE3IzI=/metode-baru-harapan-lama-sekolah.html (diakses 2026-12-23)

**Definisi.** Lama sekolah (tahun) yang diharapkan akan dirasakan anak umur 7 tahun ke atas di masa mendatang, bila peluang bersekolah pada tiap umur tetap seperti sekarang.

**Sumber data.** Susenas Maret, dikoreksi dengan jumlah siswa yang mondok (data Kementerian Agama), karena Susenas tidak menjangkau mereka.

**Contoh baca.** 2025: 13,30 tahun; 2026: 13,34 tahun.

**Jebakan.** HLS adalah **harapan**, RLS adalah **capaian**. HLS 13 tahun tidak berarti penduduk rata-rata sudah bersekolah 13 tahun.

## Rata-rata Lama Sekolah (RLS) dalam IPM
Istilah lain: RLS; mean years of schooling; MYS; rata-rata lama sekolah 25 tahun ke atas
Terkait: Rata-rata Lama Sekolah Penduduk 15 Tahun ke Atas; Harapan Lama Sekolah (HLS); Indeks Pembangunan Manusia (IPM)
Tabel: var:0000:415
Sumber: BPS, "Indeks Pembangunan Manusia 2025" (2026-04-24), hlm. PDF 38,54,188-190, https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html (diakses 2026-12-23); Berita Resmi Statistik, "Indeks Pembangunan Manusia (IPM) Indonesia tahun 2026 mencapai 76,59, meningkat 0,69 poin dibandingkan tahun sebelumnya yang sebesar 75,90." (2026-11-05), https://www.bps.go.id/id/pressrelease/2026/11/05/171255/indeks-pembangunan-manusia-ipm-indonesia-tahun-2026-mencapai-76-59-meningkat-0-69-poin-dibandingkan-tahun-sebelumnya-yang-sebesar-75-90.html (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Rata-rata Lama Sekolah (RLS)", https://sirusa.web.bps.go.id/metadata/indikator/3d64e8c7-1359-9782-8a6c-562c04c5bd87 (diakses 2026-12-23); catatan tabel var:0000:415, https://www.bps.go.id/id/statistics-table/2/NDE1IzI=/metode-baru-rata-rata-lama-sekolah.html (diakses 2026-12-23)

**Definisi.** Rata-rata jumlah tahun yang ditempuh penduduk umur **25 tahun ke atas** dalam pendidikan formal.

**Contoh baca.** 2025: 9,07 tahun; 2026: 9,16 tahun.

**Jebakan.** Publikasi Statistik Pendidikan dan beberapa tabel pendidikan memakai penduduk umur **15 tahun ke atas**. Nilainya berbeda. Untuk IPM, pakai yang 25 tahun ke atas.

## Pengeluaran Riil per Kapita yang Disesuaikan
Istilah lain: pengeluaran per kapita disesuaikan; daya beli dalam IPM; purchasing power parity; PPP IPM
Terkait: Indeks Pembangunan Manusia (IPM); Rata-rata Pengeluaran per Kapita Sebulan; Garis Kemiskinan
Tabel: var:0000:416
Sumber: BPS, "Indeks Pembangunan Manusia 2025" (2026-04-24), hlm. PDF 38,54,190-191, https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html (diakses 2026-12-23); Berita Resmi Statistik, "Indeks Pembangunan Manusia (IPM) Indonesia tahun 2026 mencapai 76,59, meningkat 0,69 poin dibandingkan tahun sebelumnya yang sebesar 75,90." (2026-11-05), https://www.bps.go.id/id/pressrelease/2026/11/05/171255/indeks-pembangunan-manusia-ipm-indonesia-tahun-2026-mencapai-76-59-meningkat-0-69-poin-dibandingkan-tahun-sebelumnya-yang-sebesar-75-90.html (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Rata-Rata Pengeluaran Riil per Kapita Setahun yang Disesuaikan", https://sirusa.web.bps.go.id/metadata/indikator/2cb43cd0-e22c-40ae-8f2b-f0c47ce36e0a (diakses 2026-12-23); catatan tabel var:0000:416, https://www.bps.go.id/id/statistics-table/2/NDE2IzI=/metode-baru-pengeluaran-per-kapita-disesuaikan.html (diakses 2026-12-23)

**Definisi.** Pengeluaran per kapita setahun yang sudah dibuat riil (harga konstan 2012) dan disetarakan daya belinya antarwilayah.

**Rumus.** Pengeluaran riil dibagi paritas daya beli. Paritas memakai metode Rao dengan 96 komoditas dan Jakarta Selatan sebagai wilayah acuan.

**Satuan.** Ribu rupiah per kapita per **tahun**.

**Contoh baca.** 2025: Rp12.802 ribu; 2026: Rp13.368 ribu.

**Jebakan.**
- Bukan pengeluaran sebenarnya yang dibayar penduduk, dan bukan pendapatan. Jangan membandingkannya dengan rata-rata pengeluaran Susenas per bulan, garis kemiskinan, atau upah.
- Metadata SIRuSa menulis "sebulan" di definisi dan "setahun" di judul. Publikasi IPM memakai setahun.

## Pertumbuhan IPM
Istilah lain: laju IPM; kecepatan IPM; kenaikan IPM
Terkait: Indeks Pembangunan Manusia (IPM)
Sumber: BPS, "Indeks Pembangunan Manusia 2025" (2026-04-24), hlm. PDF 187-195, https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html (diakses 2026-12-23); Berita Resmi Statistik, "Indeks Pembangunan Manusia (IPM) Indonesia tahun 2026 mencapai 76,59, meningkat 0,69 poin dibandingkan tahun sebelumnya yang sebesar 75,90." (2026-11-05), https://www.bps.go.id/id/pressrelease/2026/11/05/171255/indeks-pembangunan-manusia-ipm-indonesia-tahun-2026-mencapai-76-59-meningkat-0-69-poin-dibandingkan-tahun-sebelumnya-yang-sebesar-75-90.html (diakses 2026-12-23)

**Definisi dan rumus.** (IPM tahun t − IPM tahun t−1) ÷ IPM tahun t−1 × 100, dalam **persen**.

**Contoh baca.** IPM 2026 naik 0,69 **poin** dari 75,90 menjadi 76,59.

**Jebakan.** Bedakan kenaikan poin (0,69) dari pertumbuhan persen (0,69 ÷ 75,90 × 100 = 0,91 persen; hitungan sendiri). Daerah dengan IPM rendah cenderung tumbuh lebih cepat karena titik awalnya lebih rendah.

## IPM Beberapa Negara
Istilah lain: IPM dunia; HDI UNDP; peringkat IPM Indonesia
Terkait: Indeks Pembangunan Manusia (IPM)
Tabel: var:0000:293
Sumber: catatan tabel var:0000:293, https://www.bps.go.id/id/statistics-table/2/MjkzIzI=/indeks-pembangunan-manusia-beberapa-negara.html (diakses 2026-12-23); BPS, "Indeks Pembangunan Manusia 2025" (2026-04-24), hlm. PDF 36-37, https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html (diakses 2026-12-23)

**Definisi.** Tabel yang mengutip IPM antarnegara menurut UNDP.

**Jebakan.** Jangan menggabungkan angka Indonesia dari tabel ini dengan IPM provinsi atau kabupaten/kota BPS. Indikator standar hidupnya berbeda.

## Indeks Pembangunan Gender (IPG)
Istilah lain: IPG; gender development index; GDI; kesetaraan gender
Terkait: Indeks Pembangunan Manusia (IPM); Indeks Ketimpangan Gender (IKG); Indeks Pemberdayaan Gender (IDG)
Tabel: var:0000:2272; var:0000:463; var:0000:2271; var:0000:462
Sumber: BPS, "Indeks Pembangunan Manusia 2025" (2026-04-24), https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Indeks Pembangunan Gender", https://sirusa.web.bps.go.id/metadata/indikator/eb4c1558-50f9-bd3b-c92a-d063bb0eba17 (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Indeks Pembangunan Manusia (IPM) Laki-Laki", https://sirusa.web.bps.go.id/metadata/indikator/4d9474b2-6c48-0dcf-6da7-a4161520a399 (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Indeks Pembangunan Manusia (IPM) Perempuan", https://sirusa.web.bps.go.id/metadata/indikator/6be43edb-4d49-b6fb-7918-6c8311a1af59 (diakses 2026-12-23); catatan tabel var:0000:463, https://www.bps.go.id/id/statistics-table/2/NDYzIzI=/indeks-pembangunan-gender-ipg.html (diakses 2026-12-23); catatan tabel var:0000:2272, https://www.bps.go.id/id/statistics-table/2/MjI3MiMy/indeks-pembangunan-gender-menggunakan-uhh-hasil-sp2020-lf.html (diakses 2026-12-23)

**Definisi dan rumus.** IPG = IPM perempuan ÷ IPM laki-laki × 100.

**Cara baca.** Makin dekat ke 100 makin setara. Nilai di atas 100 berarti capaian perempuan lebih tinggi, jadi tetap menunjukkan jarak. Metadata BPS menggolongkan menurut jarak ke 100: sampai 2,5 kesetaraan tinggi; 2,5–5 menengah tinggi; 5–7,5 menengah; 7,5–10 menengah rendah; di atas 10 rendah.

**Jebakan.**
- IPG tinggi tidak berarti pembangunan manusia tinggi. Daerah dengan IPM rendah bisa memiliki IPG mendekati 100 karena capaian laki-laki dan perempuan sama rendahnya.
- Ada dua seri UHH (`var:0000:463` dan `var:0000:2272`), sama seperti IPM.
- IPG naik berarti lebih setara, sedangkan IKG naik berarti lebih timpang.

## Indeks Ketimpangan Gender (IKG)
Istilah lain: IKG; gender inequality index; GII; ketimpangan gender
Terkait: Indeks Pembangunan Gender (IPG); Indeks Pemberdayaan Gender (IDG); Tingkat Partisipasi Angkatan Kerja (TPAK)
Tabel: var:0000:2196
Sumber: Berita Resmi Statistik, "Nilai Indeks Ketimpangan Gender (IKG) Indonesia tercatat sebesar 0,402, menunjukkan perbaikan kesetaraan antara perempuan dan laki-laki untuk lebih sehat, berdaya, dan produktif." (2026-05-05), https://www.bps.go.id/id/pressrelease/2026/05/05/171220/nilai-indeks-ketimpangan-gender-ikg-indonesia-tercatat-sebesar-0-402-menunjukkan-perbaikan-kesetaraan-antara-perempuan-dan-laki-laki-untuk-lebih-sehat-berdaya-dan-produktif.html (diakses 2026-12-23); BPS, "Indeks Ketimpangan Gender 2025" (2026-07-31), hlm. PDF 143-145, https://www.bps.go.id/id/publication/2026/07/31/987b4d67e6676ac6661705a7/indeks-ketimpangan-gender-2025.html (diakses 2026-12-23); SIRuSa BPS, metadata indikator "Indeks Ketimpangan Gender (IKG)", https://sirusa.web.bps.go.id/metadata/indikator/b0ccd63b-8ac1-395a-9810-e4083c75037c (diakses 2026-12-23); catatan tabel var:0000:2196, https://www.bps.go.id/id/statistics-table/2/MjE5NiMy/indeks-ketimpangan-gender-ikg.html (diakses 2026-12-23)

**Definisi.** Ukuran kerugian pembangunan manusia akibat ketimpangan capaian laki-laki dan perempuan dalam tiga dimensi: kesehatan reproduksi, pemberdayaan, dan pasar kerja.

**Indikator pembentuk.**
- Kesehatan reproduksi (perempuan saja): proporsi perempuan 15–49 tahun yang melahirkan hidup dalam dua tahun terakhir tidak di fasilitas kesehatan (MTF), dan yang melahirkan pertama kali pada umur di bawah 20 tahun (MHPK20).
- Pemberdayaan: persentase anggota legislatif dan persentase penduduk 25 tahun ke atas berpendidikan SMA ke atas.
- Pasar kerja: TPAK.

**Skala.** 0–1. **Makin kecil makin baik.** Penurunan berarti ketimpangan berkurang.

**Contoh baca.** 2020 0,472; 2021 0,465; 2022 0,459; 2023 0,447; 2024 0,421; 2025 0,402. Pada 2025 terendah DKI Jakarta 0,144; tertinggi Papua Pegunungan 0,584.

**Jebakan.**
- IKG BPS **bukan** Gender Inequality Index UNDP. BPS memakai MTF sebagai pengganti angka kematian ibu dan MHPK20 sebagai pengganti angka kelahiran remaja, karena kedua angka itu tidak tersedia tiap tahun.
- Arahnya berlawanan dengan IPG dan IDG.
- Empat provinsi baru di Papua tersedia sejak 2024. Tahun 2020–2022 masih bergabung dengan provinsi induk, dan 2023 tidak tersedia.
- IKG dibentuk dengan rata-rata geometrik dan harmonik, jadi sumbangan tiap indikator tidak dapat dihitung dengan pengurangan sederhana.

## Indeks Pemberdayaan Gender (IDG)
Istilah lain: IDG; gender empowerment measure; GEM; pemberdayaan perempuan
Terkait: Indeks Pembangunan Gender (IPG); Indeks Ketimpangan Gender (IKG)
Tabel: var:0000:468; var:0000:464; var:0000:466; var:0000:467
Sumber: catatan tabel var:0000:468, https://www.bps.go.id/id/statistics-table/2/NDY4IzI=/indeks-pemberdayaan-gender-idg.html (diakses 2026-12-23); catatan tabel var:0000:464, https://www.bps.go.id/id/statistics-table/2/NDY0IzI=/keterlibatan-perempuan-di-parlemen.html (diakses 2026-12-23); catatan tabel var:0000:466, https://www.bps.go.id/id/statistics-table/2/NDY2IzI=/perempuan-sebagai-tenaga-profesional.html (diakses 2026-12-23); catatan tabel var:0000:467, https://www.bps.go.id/id/statistics-table/2/NDY3IzI=/sumbangan-pendapatan-perempuan.html (diakses 2026-12-23); BPS, "Indeks Ketimpangan Gender 2025" (2026-07-31), hlm. PDF 30, https://www.bps.go.id/id/publication/2026/07/31/987b4d67e6676ac6661705a7/indeks-ketimpangan-gender-2025.html (diakses 2026-12-23)

**Definisi.** Indeks peran perempuan yang dihitung BPS sejak 2009 bersama IPG. Variabel pembentuknya yang ditandai di tabel BPS: keterlibatan perempuan di parlemen, perempuan sebagai tenaga profesional, dan sumbangan pendapatan perempuan.

**Jebakan.**
- IPG mengukur kesetaraan **capaian** (umur, pendidikan, pengeluaran), sedangkan IDG memotret **peran**. Keduanya tidak dapat dipertukarkan.
- Data 2016 hanya tersedia untuk tingkat provinsi.
- Rumus lengkap IDG tidak ditemukan dalam sumber yang dibuka untuk berkas ini. Cari sumbernya sebelum menuliskan rumusnya.

## Perempuan di Posisi Manajerial dan Parlemen
Istilah lain: perempuan manajer; keterwakilan perempuan; kursi DPR perempuan; SDGs 5.5.1; SDGs 5.5.2
Terkait: Indeks Pemberdayaan Gender (IDG); Indeks Ketimpangan Gender (IKG)
Tabel: var:0000:2003; var:0000:2004; var:0000:2006; var:0000:2007; var:0000:1334; var:0000:1337; var:0000:2724
Sumber: SIRuSa BPS, metadata indikator "Proporsi perempuan yang berada di posisi managerial", https://sirusa.web.bps.go.id/metadata/indikator/6c56149f-01cc-7a83-3002-4eb1dc36b0ff (diakses 2026-12-23); catatan tabel var:0000:2003, https://www.bps.go.id/id/statistics-table/2/MjAwMyMy/proporsi-perempuan-yang-berada-di-posisi-managerial-menurut-provinsi.html (diakses 2026-12-23); catatan tabel var:0000:1337, https://www.bps.go.id/id/statistics-table/2/MTMzNyMy/persentase-kursi-yang-diduduki-perempuan-di-dpr-dan-dprd.html (diakses 2026-12-23); BPS, "Indikator Tujuan Pembangunan Berkelanjutan Indonesia 2025" (2025-12-30), hlm. PDF 53-54, https://www.bps.go.id/id/publication/2025/12/30/8ffdc46aa817bf0c4c47e105/indikator-tujuan-pembangunan-berkelanjutan-indonesia-2025.html (diakses 2026-12-23)

**Definisi dan rumus.** Perempuan di posisi manajerial ÷ seluruh tenaga kerja di posisi manajerial × 100 (Sakernas). Keterwakilan di parlemen adalah persentase kursi yang diduduki perempuan menurut hasil pemilu.

**Contoh baca.** Posisi manajerial 35,49 persen (2024). Parlemen pusat 20,87 persen (2019) menjadi 22,24 persen (2024).

**Jebakan.** Angka 35,49 persen **bukan** berarti 35,49 persen pekerja perempuan menjadi manajer. Penyebutnya semua manajer. Data parlemen hanya berubah setelah pemilu.

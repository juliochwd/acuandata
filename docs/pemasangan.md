# Pemasangan

Cara termudah: tempelkan [kalimat di README](../README.md#mulai) ke aplikasi AI Anda, dan agennya memasang menurut
[INSTALL_FOR_AGENTS.md](../INSTALL_FOR_AGENTS.md). Halaman ini untuk Anda yang ingin memasang sendiri.

Semua jalur memerlukan API key BPS milik sendiri; cara mendaftarnya ada di [README](../README.md#api-key-bps).

| Aplikasi | Perlu mengetik perintah? | Jalur |
|---|---|---|
| Claude Desktop | Tidak | [Claude Desktop](#claude-desktop) |
| Claude Code | Satu baris | [README](../README.md#claude-code) |
| Codex, ChatGPT desktop | Tiga baris | [Codex dan ChatGPT desktop](#codex-dan-chatgpt-desktop) |
| OpenCode, Pi | Beberapa baris | [OpenCode dan Pi](#opencode-dan-pi) |
| Claude atau ChatGPT di browser dan ponsel | | Tidak bisa. Server ini berjalan di komputer Anda. |

## Claude Desktop

Jalur ini tidak memerlukan terminal, dan Python tidak perlu dipasang. Langkahnya mengikuti
[panduan resmi Claude](https://claude.com/docs/connectors/custom/add-unlisted#install-a-local-connector-in-the-desktop-app).
Berkasnya sudah lolos pemeriksaan format, tetapi pemasangannya di aplikasi belum kami coba.

**Server data:**

1. Unduh berkas berakhiran `.mcpb` dari [halaman rilis](https://github.com/juliochwd/acuandata/releases/latest).
2. Buka **Settings > Desktop app**, lalu pilih **Manage** di samping **Extensions**. Pada sebagian versi, menunya langsung
   bernama **Extensions**.
3. Seret berkas `.mcpb` ke halaman itu, pilih **Install**, lalu isi API key.

**Panduan riset (skill):**

1. Unduh berkas `riset-bps-….zip` dari halaman rilis yang sama.
2. Buka [halaman Plugins](https://claude.ai/customize/plugins), pilih **Add > Upload plugin**, lalu pilih berkas zip itu. Pada
   tampilan lama: **Customize > Skills > + > Create skill > Upload a skill**.
3. Fitur **Code execution and file creation** harus aktif di **Settings > Capabilities**.

Coba dengan pertanyaan: *Berapa persentase penduduk miskin Indonesia pada Maret 2026? Sertakan sitasinya.* Jawabannya harus
menyebut judul tabel, satuan, tautan BPS, dan tanggal akses.

Bila organisasi Anda membatasi ekstensi, menu **Extensions** tidak muncul. Mintalah izin kepada pengelola akunnya.

## Python

Selain Claude Desktop, semua aplikasi memerlukan Python 3.9 atau lebih baru yang dapat dijalankan dengan perintah `python3`. Tidak
ada paket tambahan yang perlu dipasang.

- **Windows:** pasang [Python install manager](https://www.python.org/downloads/windows/), pemasang resmi dari python.org.
  Pemasang ini menyediakan perintah `python3`, sedangkan pemasang lama tidak.
- **macOS:** jalankan `python3 --version` di Terminal. Bila belum ada, macOS menawarkan *command line developer tools* dari Apple.
  Pilih **Install** dan tunggu sampai selesai. Sebelum itu, server gagal dengan pesan `xcrun: error` atau
  `python3: command not found`.
- **Linux:** biasanya sudah ada.

## Git

Claude Code dan Codex memakai Git untuk mengambil AcuanData dari GitHub. Di Windows, Git tidak terpasang sejak awal. Tanpa Git,
unduh [berkas zip repo ini](https://github.com/juliochwd/acuandata/archive/refs/heads/main.zip), ekstrak ke folder tetap, lalu pakai
alamat folder itu sebagai pengganti `juliochwd/acuandata` pada perintah pemasangan. Apit alamat dengan tanda petik bila mengandung
spasi.

## Codex dan ChatGPT desktop

Keduanya memakai pengaturan yang sama. Dua perintah ini memasang server dan skill sekaligus:

```bash
codex plugin marketplace add juliochwd/acuandata
codex plugin add acuandata@acuandata
```

Perintah kedua menampilkan folder pemasangannya sebagai `Installed plugin root`. Folder itu dipakai untuk
[menyimpan key](#menyimpan-key). Bila `codex` tidak ditemukan di macOS, pakai
`/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`.

ChatGPT di browser hanya menerima server MCP yang berjalan di internet, sehingga server lokal ini tidak bisa dipakai di
sana.

## OpenCode dan Pi

1. Unduh repo ini ke folder tetap, misalnya `~/acuandata`.
2. Salin skill ke folder yang dibaca keduanya:

   ```bash
   mkdir -p ~/.agents/skills && cp -R ~/acuandata/plugins/acuandata/skills/riset-bps ~/.agents/skills/
   ```

3. Tambahkan server. Untuk OpenCode:

   ```bash
   opencode mcp add acuandata --global -- python3 ~/acuandata/plugins/acuandata/server.py
   ```

   Untuk Pi:

   ```bash
   pi mcp add acuandata -- python3 ~/acuandata/plugins/acuandata/server.py
   ```

4. [Simpan key](#menyimpan-key), lalu periksa dengan `opencode mcp list` atau `pi mcp list`. Server `acuandata` harus tersambung.

## Menyimpan key

Jalankan `set-key` dari folder AcuanData. Key yang diketik tidak tampil di layar dan ditulis ke berkas pribadi
`~/.config/acuandata/bps_api_key`, yang dibaca oleh semua aplikasi di atas:

```bash
python3 ~/acuandata/plugins/acuandata/skills/riset-bps/scripts/bps.py set-key
```

Untuk pemasangan lewat Codex, ganti `~/acuandata/plugins/acuandata` dengan folder pada `Installed plugin root`. Bila agen AI yang
menjalankan perintah ini, muncul jendela kecil tempat Anda menempelkan key, sehingga agen tidak melihatnya. Key juga bisa diberikan
lewat variabel lingkungan `BPS_API_KEY`.

## Tanpa MCP

Skrip di dalam skill melakukan hal yang sama dan hanya memerlukan Python 3.9 atau lebih baru:

```bash
python3 ~/acuandata/plugins/acuandata/skills/riset-bps/scripts/bps.py search "persentase penduduk miskin" --region "Jawa Timur"
```

## Pengaturan tambahan

| Variabel | Kegunaan |
|---|---|
| `BPS_API_KEY` | API key. Mengalahkan berkas pribadi, tetapi kolom key di pengaturan plugin didahulukan. |
| `ACUANDATA_OUTPUT_DIR` | Satu-satunya folder tempat dataset boleh disimpan. Bawaannya `~/Documents/AcuanData`. |
| `ACUANDATA_CACHE=off` | Mematikan penyimpanan sementara jawaban BPS. |

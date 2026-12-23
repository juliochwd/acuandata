# Pemasangan

Pilih jalur menurut aplikasi yang Anda pakai. Semua jalur memerlukan API key BPS milik sendiri; cara mendaftarnya ada di
[README](../README.md#pemasangan).

| Aplikasi | Perlu mengetik perintah? | Jalur |
|---|---|---|
| Claude Desktop | Tidak | [Claude Desktop](#claude-desktop) |
| Claude Code | Satu baris | [README](../README.md#claude-code) |
| Codex, ChatGPT desktop, OpenCode, Pi | Ya, beberapa baris | [Aplikasi lain](#aplikasi-lain) |
| Claude atau ChatGPT di browser dan ponsel | | Tidak bisa. Server ini berjalan di komputer Anda. |

## Claude Desktop

Jalur ini tidak memerlukan terminal, dan Python tidak perlu dipasang. Langkahnya mengikuti
[panduan resmi Claude](https://claude.com/docs/connectors/custom/add-unlisted#install-a-local-connector-in-the-desktop-app).
Berkasnya sudah lolos pemeriksaan format, tetapi pemasangannya di aplikasi belum kami coba.

**Server data:**

1. Unduh `acuandata-0.1.0.mcpb` dari [halaman rilis](https://github.com/juliochwd/acuandata/releases) (tersedia mulai
   rilis pertama).
2. Buka **Settings > Desktop app**, lalu pilih **Manage** di samping **Extensions**. Pada sebagian versi, menunya langsung
   bernama **Extensions**.
3. Seret berkas `.mcpb` ke halaman itu, pilih **Install**, lalu isi API key.

**Panduan riset (skill):**

1. Unduh `riset-bps-0.1.0.zip` dari halaman rilis yang sama.
2. Buka [halaman Plugins](https://claude.ai/customize/plugins), pilih **Add > Upload plugin**, lalu pilih berkas zip itu. Pada
   tampilan lama: **Customize > Skills > + > Create skill > Upload a skill**.
3. Fitur **Code execution and file creation** harus aktif di **Settings > Capabilities**.

Coba dengan pertanyaan: *Berapa persentase penduduk miskin Indonesia pada Maret 2026? Sertakan sitasinya.* Jawabannya harus
menyebut judul tabel, satuan, tautan BPS, dan tanggal akses.

Bila organisasi Anda membatasi ekstensi, menu **Extensions** tidak muncul. Mintalah izin kepada pengelola akunnya.

## Aplikasi lain

### Persiapan, sekali saja

1. Pastikan Python 3.9 atau lebih baru terpasang dan dapat dijalankan dengan perintah `python3`. Tidak ada paket
   tambahan yang perlu dipasang.
   - **Windows:** pasang [Python install manager](https://www.python.org/downloads/windows/), pemasang resmi dari
     python.org. Pemasang ini menyediakan perintah `python3`, sedangkan pemasang lama tidak.
   - **macOS:** jalankan `python3 --version` di Terminal. Bila belum ada, macOS menawarkan *command line developer tools*
     dari Apple. Pilih **Install** dan tunggu sampai selesai. Sebelum itu, server gagal dengan pesan `xcrun: error` atau
     `python3: command not found`.
   - **Linux:** biasanya sudah ada.
2. Unduh repo ini ke folder tetap, misalnya `~/acuandata`.
3. Simpan API key BPS Anda. Ketikan tidak tampil di layar, dan key ditulis ke berkas pribadi
   `~/.config/acuandata/bps_api_key`:

```bash
python3 ~/acuandata/plugins/acuandata/skills/riset-bps/scripts/bps.py set-key
```

Di aplikasi mana pun, key juga bisa diberikan lewat variabel lingkungan `BPS_API_KEY`.

### Skill

Codex, OpenCode, dan Pi membaca skill dari folder yang sama. Salin sekali untuk ketiganya:

```bash
mkdir -p ~/.agents/skills && cp -R ~/acuandata/plugins/acuandata/skills/riset-bps ~/.agents/skills/
```

### Codex dan ChatGPT desktop

Keduanya memakai pengaturan yang sama, `~/.codex/config.toml`:

```toml
[mcp_servers.acuandata]
command = "python3"
args = ["/jalur/lengkap/ke/acuandata/plugins/acuandata/server.py"]
```

ChatGPT di browser hanya menerima server MCP yang berjalan di internet, sehingga server lokal ini tidak bisa dipakai di
sana.

### OpenCode

Tambahkan ke `~/.config/opencode/opencode.json`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "acuandata": {
      "type": "local",
      "command": ["python3", "/jalur/lengkap/ke/acuandata/plugins/acuandata/server.py"],
      "enabled": true
    }
  }
}
```

### Pi

```bash
pi mcp add acuandata -- python3 ~/acuandata/plugins/acuandata/server.py
```

Periksa dengan `pi mcp list`. Hasilnya harus menyebut `connected, 8 tools`.

### Tanpa MCP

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

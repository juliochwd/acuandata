# AcuanData

AcuanData helps researchers, lecturers and students find, read and cite official Indonesian statistics from the
BPS WebAPI. It adds a research skill and a small server that runs on your own computer. Every figure comes with its
table title, ID, region, period, unit, source link and access date. Missing data is reported as missing, never
estimated.

*Layanan ini menggunakan API Badan Pusat Statistik (BPS).* This service uses the API of Badan Pusat Statistik (BPS,
Statistics Indonesia). AcuanData is a personal project. Its author is an employee of BPS, but AcuanData is not an
official BPS product, does not represent BPS, and is not endorsed by BPS or Anthropic.

## What you can ask

- "Ambil persentase penduduk miskin Provinsi Jawa Timur sepuluh tahun terakhir, lengkap dengan satuan, periode, dan
  sitasinya."
- "Bandingkan tingkat pengangguran terbuka Papua dan Indonesia, lalu periksa apakah ada perubahan metode dalam
  deretnya."
- "Tampilkan nilai ekspor kopi Indonesia per bulan tahun 2025 beserta kode HS yang dipakai."
- "Which BPS variables measure inequality between regencies in Sulawesi Selatan, and for which years?"
- "Periksa naskah skripsi saya: apakah semua angka BPS punya sumber dan tanggal akses?"

## What you need

1. **Your own BPS API key.** It is free. Register an application at <https://webapi.bps.go.id/developer/>. BPS gives
   one key per application and does not allow sharing it. The form can be filled in like this:

   | Field | Example |
   |---|---|
   | Application Title | AcuanData |
   | Application URL | `https://github.com/juliochwd/acuandata`, or your own page |
   | Type of Application | Web Application |
   | Information | Pemakaian pribadi nonkomersial. Mencari, mengambil, dan mengutip data BPS lewat asisten AI untuk skripsi. |
2. **Python 3.9 or newer**, started as `python3`. On macOS, run `python3 --version` in Terminal once: if Python is
   missing, macOS offers Apple's command line developer tools. Choose **Install** and wait until it is done; until then
   the server fails with `xcrun: error` or `python3: command not found`. Most Linux systems have it. On Windows, install the
   [Python install manager](https://www.python.org/downloads/windows/), which provides the command `python3`; the older
   installer does not. No packages are installed.

Install it in Claude Code with one line:

```
/plugin install acuandata --marketplace juliochwd/acuandata
```

In Codex and the ChatGPT desktop app:

```
codex plugin marketplace add juliochwd/acuandata
codex plugin add acuandata@acuandata
```

For OpenCode, Pi and Claude Desktop, or to let your AI agent do it, see
[INSTALL_FOR_AGENTS.md](https://github.com/juliochwd/acuandata/blob/main/INSTALL_FOR_AGENTS.md).

When you enable the plugin, Claude Code asks for the key and keeps it in its credential store. Only the server sees a key
entered there. The script inside the skill, used where the server is not available, reads the environment variable
`BPS_API_KEY` if you have set one, and otherwise the private file `~/.config/acuandata/bps_api_key`. The assistant can write
that file for you with the command below: it opens a small window for the key, so the key does not pass through the chat. In
your own terminal the same command asks for the key without showing it:

```
python3 plugins/acuandata/skills/riset-bps/scripts/bps.py set-key
```

If you leave the field in the plugin settings empty, the server looks in the same two places.

## What it contains

| Part | What it does |
|---|---|
| Skill `riset-bps` | How to choose an indicator, check units, base years and method changes, cite BPS, pick a statistical method, and write or review an article, thesis or dissertation. Includes a manuscript checker. |
| Server `acuandata` | Eight tools: search, browse, look up codes, describe a table, get figures, get trade data, open a document, and save a dataset. |

Seven tools only read. `bps_save_dataset` writes a table as CSV and Excel files, with a citation (RIS) and a JSON source
record, to a folder you choose, by default `Documents/AcuanData`. It never overwrites a file, never writes into hidden folders, and never writes outside your home
folder.

## What it runs, sends and stores

- **Runs:** `python3 server.py`, a program on your computer that uses only the Python standard library. Nothing is
  downloaded to run it. The skill can run `bps.py` and `check_manuscript.py` from its own folder.
- **Reads:** the key as described above. The manuscript checker reads one file, the one you name, on your computer.
  AcuanData does not send it anywhere. Nothing else of yours is read.
- **Sends:** search words, table and region codes, and your API key, to `webapi.bps.go.id` over HTTPS. Nothing goes to
  the developer, and there is no telemetry.
- **Stores:** answers from BPS in `~/.cache/acuandata` (on Windows in `%LOCALAPPDATA%\acuandata`), without your key.
  They are reused for up to seven days, and older ones are removed at the next use. Set `ACUANDATA_CACHE=off` to switch
  this off, or delete the folder at any time.

The [privacy policy](https://github.com/juliochwd/acuandata/blob/main/PRIVACY.md) has the details.

## Troubleshooting

| Message or symptom | What to do |
|---|---|
| "No BPS API key is configured" | Enter the key in the plugin settings, or store it in the private file named above. |
| The server does not start, or the assistant has no `bps_*` tools | Check that `python3 --version` in a terminal shows 3.9 or newer. If not, install Python as described above, then restart the app. Without Python the server cannot send a message of its own, so the skill makes the assistant explain this step. |
| BPS rejects the key | Copy it again from the developer page. It has letters and digits only. |
| "The BPS request limit for this key is used up" | Wait a minute. AcuanData sends at most 50 requests a minute. BPS sets its own limit and can change it; in December 2026 its answers named 60 a minute, 1,000 an hour and 10,000 a day. |
| A year or region is empty | BPS has not published it. The answer names what is missing. |

## Limits

BPS decides what is published: figures below the kecamatan level are rare, and survey microdata is not in the WebAPI.
Results that you process are no longer official BPS figures. The choice of method and the responsibility for your
academic work stay with you. Commercial use of BPS data through the API needs approval from BPS. The
[terms of use](https://github.com/juliochwd/acuandata/blob/main/TERMS.md) say this in full.

Licensed under [MIT](LICENSE). Data belongs to BPS and is subject to its terms.

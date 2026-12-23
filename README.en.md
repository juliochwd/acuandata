# AcuanData

**Official Indonesian statistics for theses, dissertations and journal articles, through an AI assistant.** Ask in everyday
language. The answer holds figures from the tables of Badan Pusat Statistik (BPS, Statistics Indonesia) with their unit,
source link, access date and what to watch out for. No programming needed.

[Get started](#get-started) · [Example](#example) · [Supported applications](#supported-applications) · [Bahasa Indonesia](README.md)

## Get started

Open an AI application on your computer (Claude Code, Codex, OpenCode or Pi), start a new conversation and paste this sentence:

```
Please install AcuanData in this application. Follow the instructions at https://raw.githubusercontent.com/juliochwd/acuandata/main/INSTALL_FOR_AGENTS.md. First explain what will be added, then wait for my approval.
```

The AI does the rest: it installs AcuanData, asks for your BPS API key in a small window (not in the conversation), and reads one
figure to prove that it works. The key is free, at <https://webapi.bps.go.id/developer/>.

In **Claude Desktop** the same sentence makes the AI guide you step by step. AcuanData cannot be used in a browser or on a phone.
To install it yourself, see [Installation](#installation).

> **This service uses the API of Badan Pusat Statistik (BPS).** AcuanData is a personal project. Its author is an
> employee of BPS, but AcuanData is not an official BPS product, does not represent BPS, and is not endorsed by BPS or
> Anthropic.

**Status:** version 0.1.0, still being tested. See the [results per application](#supported-applications).

## Example

> **How has the poverty rate of Jawa Timur developed over the last five years? Give the source, and what I should keep in mind
> when comparing the years.**
>
> | Period | Poor population (%) | Change (percentage points) |
> |---|---:|---:|
> | March 2022 | 10.38 | |
> | March 2023 | 10.35 | −0.03 |
> | March 2024 | 9.79 | −0.56 |
> | March 2025 | 9.50 | −0.29 |
> | March 2026 | 9.06 | −0.44 |
>
> - Compare March with March. There is no figure for September 2023, because the survey (Susenas) was not held then.
> - A small difference such as 0.03 percentage points is not necessarily statistically significant.
>
> Badan Pusat Statistik. (2026).
> [*Persentase Penduduk Miskin (P0) Menurut Provinsi dan Daerah*](https://www.bps.go.id/id/statistics-table/2/MTkyIzI=/persentase-penduduk-miskin-p0-menurut-provinsi-dan-daerah.html).
> Accessed 23 December 2026.

Codex gave this answer with AcuanData on 23 December 2026; question and answer were in Indonesian and are translated and shortened
here. The figures were compared with the BPS table; the column with the change is calculated.

## Why it is safe for scientific work

- **It does not invent figures.** Missing data is reported as missing.
- **Every figure has a source:** table title, ID, region, period, unit, link and access date.
- **It warns** when the base year, method, status or boundaries change within a series.
- **It separates** BPS data, your own calculations, and interpretation.
- **It does not guess names.** A request for Niger is not answered with figures of Nigeria, and a request for Bandung comes with
  a warning that there is a regency and a city of that name.
- **It is repeatable.** Datasets are saved as Excel and CSV files, with a citation for Mendeley or Zotero and a record of
  their source.

## Parts

- **MCP server** (`plugins/acuandata/server.py`): a small program on your computer that reads the BPS WebAPI through
  eight tools. MCP (Model Context Protocol) is the standard way to connect AI applications to data.
- **Agent Skill** (`plugins/acuandata/skills/riset-bps`): how to choose an indicator, check data, cite and write. It
  carries its own script for applications without MCP, and a manuscript checker.

Both use the same code for access to BPS, `bps_core`, which has no dependencies.

## Installation

BPS does not allow sharing a key, so everyone needs their own. Never paste it into a chat.

**Claude Code** needs Python 3.9 or newer and no packages. On macOS, run `python3 --version` in Terminal once before you
install. If Python is missing, macOS offers Apple's command line developer tools; choose **Install** and wait until it is
done. Without them the server cannot start, and the message holds `xcrun: error` or `python3: command not found`. On
Windows, install the [Python install manager](https://www.python.org/downloads/windows/) first. Then:

```
/plugin install acuandata --marketplace juliochwd/acuandata
```

**Claude Desktop:** no terminal and no Python needed. Download the `.mcpb` file from the
[releases page](https://github.com/juliochwd/acuandata/releases/latest), drag it onto the **Extensions** page in the settings, and enter the key.

**Codex and ChatGPT desktop:** run `codex plugin marketplace add juliochwd/acuandata`, then
`codex plugin add acuandata@acuandata`. How to store the key is in [docs/pemasangan.md](docs/pemasangan.md#menyimpan-key).

**OpenCode and Pi:** see [docs/pemasangan.md](docs/pemasangan.md#opencode-dan-pi) (in Indonesian; the commands are the same in any
language), or let your agent follow [INSTALL_FOR_AGENTS.md](INSTALL_FOR_AGENTS.md).

## Supported applications

"Tested" means that it was tried with real questions.

| Application | MCP server | Skill | Status |
|---|---|---|---|
| Codex CLI | Yes | Yes | Tested, 127 questions |
| OpenCode | Yes | Yes | Tested, 14 questions; 3 did not finish within the time limit |
| Claude Code | Yes | Yes | Server connects on macOS and Windows; tested, 63 questions, 5 of them through the server |
| Pi | Yes | Yes | Server connects; not tried in a conversation |
| ChatGPT desktop | Yes | | Shares the settings of Codex; not tried in the app |
| Claude Desktop | Yes | Yes | The packages pass the format check; not tried in the app |
| Claude and ChatGPT in a browser or on a phone | No | | This server runs on your computer |

On 55 questions that are easy to answer wrongly, correct answers rose from 44 to 54 in Codex and from 46 to 55 in Claude Code when
AcuanData was used. [docs/pengujian.md](docs/pengujian.md) (Indonesian) has the details, the limits of this test, and what has not been
tested.

## Limits

BPS decides what is published. Figures below the kecamatan level are rare, and survey microdata is not in the WebAPI.
Processed results are not official BPS products. Methodological choices and academic responsibility stay with the
author. Commercial use needs approval from BPS.

## More

[Library extension](extensions/library/README.en.md), an optional addition for questions about the text of BPS publications ·
[Test results](docs/pengujian.md) (Indonesian) · [Notes on the BPS WebAPI](docs/webapi-bps/README.md) (Indonesian) · [Terms](TERMS.md) · [Privacy](PRIVACY.md) · [Security](SECURITY.md) ·
[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Code is licensed under [MIT](LICENSE). Data belongs to BPS and is subject to its terms.

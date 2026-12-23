# AcuanData Library

[Bahasa Indonesia](README.md)

An optional extension of [AcuanData](../../README.en.md). It searches the **text of BPS publications** that you add as PDF,
together with the concept notes of AcuanData, and gives the assistant passages with their title, page and source. AcuanData
works fully without it.

> Figures never come from here. Tables in a PDF are left out, and figures are still read with `bps_get_data`.

## Do I need it?

| You want to | AcuanData is enough | You need this extension |
|---|---|---|
| Find tables and get figures | Yes | |
| Know what an indicator means, how its method changed, and common mistakes | Yes, with `bps_lookup` | |
| Ask about the text of a publication, such as the methodology in a PDF | | Yes |

## How it works

1. **Keyword search** matches terms. It is always available, without a model and without internet.
2. **[LightRAG](https://github.com/HKUDS/LightRAG)** finds text with a similar meaning, and related concepts. This is called
   RAG (retrieval-augmented generation): the assistant reads the relevant passages first and answers after that.
3. Both results are merged. Notes and pages of publications are shown side by side.

To compare meanings, a model turns text into a list of numbers:

| Model | Used | Needs |
|---|---|---|
| multilingual-e5-small on your computer | Always, this is the default | One download of 135 MB |
| Nemotron 3.5 Embed 8B and Rerank 8B by NVIDIA, through OpenRouter | When you choose it | An OpenRouter key and `ACUANDATA_LIBRARY_MODELS=nemotron` |

When Nemotron fails, the model on your computer steps in. When that is missing too, keyword search still works. Every result names the way it was made in `method`, and what was not
available in `warnings`. The index is built without a language model, so it costs no tokens.

## Installation

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and a copy of this repository, for example in
`~/acuandata`.

```bash
# Download the model and prepare the index.
uv run --project ~/acuandata/extensions/library --frozen --no-dev acuandata-library setup
```

Then register the server. In Claude Code:

```bash
claude mcp add acuandata-library -- uv run --project ~/acuandata/extensions/library --frozen --no-dev acuandata-library serve
```

In other applications, use the same command in the way shown in
[docs/pemasangan.md](../../docs/pemasangan.md#opencode-dan-pi) (in Indonesian).

## Use

| Tool | Purpose |
|---|---|
| `bps_search_library` | Search concept notes and pages of publications |
| `bps_add_publication` | Add a PDF from bps.go.id, by the link that `bps_get_document` gives. It takes no file from your computer |
| `bps_remove_publication` | Remove a publication, for example because BPS withdrew it |
| `bps_library_status` | Show what is in the library and which models are ready |

The same functions work in a terminal: `acuandata-library search|add|remove|status`. A PDF of BPS that is already on your
computer can be added only from there, by you. The `add` command says where the text can be sent and waits for your answer, and
refuses to run without a terminal. The file must show the name of BPS and a catalogue or publication number on its first pages.
A page number is the position in the PDF and can differ from the printed one.

## Nemotron through OpenRouter (optional)

Without this part no text leaves your computer, also when you already have an OpenRouter key for something else.

Nemotron is not the default for two reasons. Its free service answered none of our requests on 23 December 2026 between 12:38
and 15:35 UTC, and NVIDIA may keep the text it is sent. Its quality is not measured yet.

To use it, store your key (what you type is not shown), and set `ACUANDATA_LIBRARY_MODELS=nemotron` for the server:

```bash
uv run --project ~/acuandata/extensions/library --frozen --no-dev acuandata-library key
```

- Every user brings their own key from <https://openrouter.ai/settings/keys>. It is read from `OPENROUTER_API_KEY` or
  `~/.config/acuandata/openrouter_api_key`, and sent to `openrouter.ai` only.
- **Only free models are called.** The name of a model has to end in `:free`. If an answer ever reports a cost, OpenRouter is
  not used again until the server restarts.
- OpenRouter limits free models to 20 requests a minute, and to 50 a day, or 1,000 a day if you ever bought at least 10
  credits. A new search takes at most two requests, and a repeated one none. The index of the notes takes about 16
  requests, and a publication of 250 pages about 10.
- When the quota is used up, the model on your computer steps in until it is back.
- **Your questions, the notes, and the text of the publications you add are sent to OpenRouter and NVIDIA.** For these free
  models NVIDIA logs the use and may use it to improve its products. Do not enter personal or confidential text.

## Test results

Measured on 23 December 2026 with the local model, 257 concepts and four BPS publications (1,702 passages). The numbers are
questions whose answer is among the first four notes or the first four pages.

| Questions | Everyday words: no model | with LightRAG | With BPS terms: no model | with LightRAG |
|---|---|---|---|---|
| Concepts, written for this extension (140) | 104 | 111 | 137 | 139 |
| Traps, written by the authors of the notes (55) | 53 | 52 | 55 | 55 |
| Randomly drawn pages of publications (31) | 26 | 28 | 30 | 31 |

- **The terms of BPS matter most.** That is why the search tool asks the assistant for them in `keywords`.
- LightRAG helps a little, mainly with everyday language. The difference is small for this number of questions.
- For the concept notes alone, `bps_lookup` of AcuanData is as good.
- A search takes 20 to 40 milliseconds. The index of the notes is ready in 12 to 17 seconds, and four publications in about a
  minute.

**Limits of this test.** The developer wrote the questions on concepts and publications and all BPS terms, and a result counts
by its heading or page, not by the final answer of an assistant. **The Nemotron models are not measured yet**, because their
service at NVIDIA failed during the whole test. These numbers were measured on Linux. The tests of the code also pass on
macOS and Windows.

**Tried in applications** on macOS: Claude Code reports the server as connected, and Codex answered five questions with it and
AcuanData together. The results are in [docs/pengujian.md](../../docs/pengujian.md#ekstensi-pustaka) (Indonesian). Other
applications have not been tried.

Repeat the measurement with `uv run python evaluation/run.py`.

## Data on your computer

| What | Where |
|---|---|
| Text of the publications you added | `~/.local/share/acuandata/library` |
| Models and indexes | `~/.cache/acuandata/library` |
| OpenRouter key | `~/.config/acuandata/openrouter_api_key` |

On Windows the first two are in `%LOCALAPPDATA%\acuandata\library`. The index can be deleted at any time and is made again. The
text of publications belongs to BPS. Do not share that folder.

## Settings

| Variable | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | OpenRouter key. Goes before the private file. |
| `ACUANDATA_LIBRARY_MODELS` | `local` (default) for the model on your computer, or `nemotron` to try Nemotron first |
| `ACUANDATA_KNOWLEDGE` | Other folders with Markdown notes, separated by `:` (Windows `;`) |

## License

[MIT](../../LICENSE). LightRAG and multilingual-e5-small are MIT licensed as well. The Nemotron models follow the terms of NVIDIA
and OpenRouter. This extension is not an official product of BPS, NVIDIA or OpenRouter.

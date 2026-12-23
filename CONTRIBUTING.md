# Contributing

You do not have to write code to help. Reports from researchers about wrong figures, unclear answers and journal rules are
as useful as patches. Indonesian and English are both fine. *Bahasa Indonesia boleh dipakai di laporan dan diskusi.*

| You want to | Go to |
|---|---|
| Report a wrong figure, unit, period or citation | [Issue form](https://github.com/juliochwd/acuandata/issues/new?template=angka-salah.yml) |
| Report a problem with the installation | [Issue form](https://github.com/juliochwd/acuandata/issues/new?template=masalah.yml) |
| Add the rules of a journal or campus | [docs/menambah-jurnal.md](docs/menambah-jurnal.md) (in Indonesian) |
| Report a security problem | [SECURITY.md](SECURITY.md), not a public issue |
| Change code | The sections below |

Bug reports about a wrong number, unit, period or citation come first. Include the question, the ref of the table, the
result, and the public BPS page that shows the right value. Never include an API key.

## Set up

```bash
uv sync
```

Run what continuous integration runs:

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy plugins/acuandata tests && uv run pytest
```

The plugin also has to work on Python 3.9 without packages. Only the tests that use the official SDK as a client are
skipped there:

```bash
uv run --no-project --isolated --python 3.9 --with pytest pytest
```

## Tests

Tests replay recorded answers from `tests/fixtures`, so they need neither a key nor the network. `uv run pytest --record`
adds missing recordings with your own key and removes the key and temporary download links from them. Look at new
recordings before you commit them. `uv run pytest -m live` compares a few known figures with the real service.

## Evaluation cases

`plugins/acuandata/evals` holds a few cases for `claude plugin eval`: a figure with its source, a figure that does not exist,
a paragraph with mistakes, and two questions for which the skill must stay silent. They need no API key and no connection to
BPS: the tools answer from recordings in `evals/mocks`, or in the `mocks` folder of a case. Each run uses your own Claude
account, so start with one case and one run:

```bash
claude plugin eval plugins/acuandata --case poverty-rate-with-source --runs 1 --ablation none --no-publish
```

Reports go to `evals/results/`, which Git ignores. Do not add `--mocks off`: an evaluation passes no API key to the server, so
every question to BPS would fail.

`tests/test_evals.py` holds the arguments of each recorded answer and checks that the server still gives exactly that answer.
After a change to a tool or its text, renew the recordings with `uv run pytest --record tests/test_evals.py`.

## Where things belong

| Place | Content |
|---|---|
| `plugins/acuandata/skills/riset-bps/scripts/bps_core` | Everything about the BPS WebAPI. Standard library only, Python 3.9 |
| `plugins/acuandata/server.py` | The tools: their descriptions, arguments and results |
| `plugins/acuandata/mcp_stdio.py` | The protocol: messages, versions and errors. Knows nothing about BPS |
| `plugins/acuandata/arguments.py`, `schema.py` | Checking arguments, and writing schemas |
| `plugins/acuandata/skills/riset-bps` | How to do research with the data |
| `docs/webapi-bps` | What the BPS documentation says and what the service really does |

## Rules

- Never fill a gap with an estimate. Report it.
- Every figure keeps its source, unit, period and notes.
- When BPS behaves differently from its documentation, record both with the date in `docs/webapi-bps/perilaku-nyata.md`.
- Code, tool names and commit messages are in English. Text for users is in plain Indonesian and English.
- Raise the version in `bps_core/__init__.py`, `plugin.json`, `SKILL.md` and `CHANGELOG.md` together. A test checks this.

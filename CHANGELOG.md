# Changelog

This project follows [Semantic Versioning](https://semver.org/) and the format of
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-12-24

### Added

- `INSTALL_FOR_AGENTS.md`: a person pastes one sentence into an AI application, and its agent installs AcuanData, asks for the
  key outside the chat, and proves with one figure that it works.
- MCP server with eight tools for tables, trade data, documents and codes of the BPS WebAPI. It needs Python 3.9 or
  newer and no packages.
- Agent Skill `riset-bps` with guidance on finding, checking and citing data, statistical methods, academic writing and
  the journals JSTAR and ASKS.
- Command line script with the same functions for applications without MCP, and a manuscript checker.
- Notes on more than 250 concepts with definition, formula, changes, pitfalls and BPS sources, shown with the national
  tables they belong to. Links that rest on the title of a table only are marked as not confirmed.
- When BPS finds no table for the words, the tables of the region with the most similar titles, marked as such.
- Addresses of 849 metadata pages of BPS indicators.
- Provenance for every result, and warnings about base years, methods, status, boundaries and missing figures. Also about
  errors that BPS does not mention: changes of unit, shifted columns, figures larger than their total, and two figures
  for the same label.
- Rankings of provinces, regencies or cities that are ordered before a long list is cut, never mix levels, and count a
  region once that BPS lists under an old and a new code.
- Rankings leave out only what is called a total, such as Jumlah, GRAND TOTAL, or Tahunan among months, and always name it.
  Rows that may stand for several others, such as PDRB or TOTAL AFRICA, stay in and are named in the warning.
- Names are matched by whole words, and every reading that could surprise is named in a warning, such as the two countries
  called Kongo.
- Saved datasets come as CSV and Excel files, with a citation in RIS format and a record of the source. Text that Excel would
  run as a formula is saved as text.
- The API key comes from the settings of the plugin or extension, the variable `BPS_API_KEY`, or a private file, which
  `set-key` writes. When an AI agent runs `set-key`, a small window asks for the key, so it does not pass through the chat.
- Plugin for Claude Code and for Codex, which installs the server and the skill together, extension for Claude Desktop, and
  instructions for OpenCode, Pi and other applications.
- When Python is missing, the skill makes the assistant say so, with the step for macOS, Windows or Linux.
- Evaluation cases that answer from recordings, so they need neither an API key nor a connection to BPS.
- Optional extension `extensions/library`: search in the text of BPS publications, built on LightRAG, with a
  small model on your own computer or, if you choose them, the free Nemotron models at OpenRouter.

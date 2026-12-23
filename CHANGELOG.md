# Changelog

This project follows [Semantic Versioning](https://semver.org/) and the format of
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Changed

- Rankings of rows that are no regions leave out only what is called a total, such as Jumlah, GRAND TOTAL, or Tahunan among
  months, and always name it. A number such as "Jumlah Penduduk" stays in. Rows that may stand for several others, such as
  PDRB or TOTAL AFRICA, are named in the warning, which also says that a group can stand beside its members.
- Looking up the code of "Kongo" warns that two countries have this name.
- Text in a CSV file that Excel would run as a formula is saved as text. No label of BPS seen so far is of that kind.
- When Python is missing, the skill makes the assistant say so, with the step for macOS, Windows or Linux.
- The evaluation cases answer from recordings, so they need neither an API key nor a connection to BPS.
- Claude Code hands the key of the plugin settings to the server as `CLAUDE_PLUGIN_OPTION_BPS_API_KEY`. `BPS_API_KEY` works
  as before everywhere, and now also when the field in the plugin settings is empty.
- The icon is in `.claude-plugin/`. The field `network` is gone from `plugin.json`, because the plugin directory refuses it.

## [0.1.0] - not released yet

### Added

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
- Rankings of provinces, regencies or cities that are ordered before a long list is cut, never mix levels, leave out
  totals, and count a region once that BPS lists under an old and a new code.
- Names are matched by whole words, and every reading that could surprise is named in a warning.
- Saved datasets come as CSV and Excel files, with a citation in RIS format and a record of the source.
- Claude Code plugin, Claude Desktop extension, and instructions for Codex, ChatGPT desktop, OpenCode and Pi.
- Optional extension `extensions/library`: search in the text of BPS publications, built on LightRAG, with a
  small model on your own computer or, if you choose them, the free Nemotron models at OpenRouter.

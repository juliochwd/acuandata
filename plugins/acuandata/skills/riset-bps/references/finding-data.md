# Finding the right table

## Contents
- [Kinds of sources](#kinds-of-sources)
- [National or regional website](#national-or-regional-website)
- [Search that works](#search-that-works)
- [Reading a result](#reading-a-result)
- [Trade](#trade)
- [When nothing fits](#when-nothing-fits)
- [Reading a publication](#reading-a-publication)

## Kinds of sources

| Ref | Source | Good for | Watch out for |
|---|---|---|---|
| `var:3500:497` | Dynamic table | Series over years, months or quarters | Often several versions with other base years |
| `simdasi:3500:…` | Yearbook, *Daerah Dalam Angka* | Many indicators for one region, down to kecamatan in regency yearbooks | One table per year; columns and titles can change between years |
| `static:0000:1494` | Static table | Long historical series, special tabulations | Text cells as published; decide yourself what dot and comma mean |
| `census:sp2020:1` | Census | Population and agriculture at one point in time | Needs an `area`; includes the level below it. With several indicators, the column `indicator` names the one of each row |
| `sdgs:2` | SDGs service | Breakdown by sex, age, disability, welfare group | No page of its own; units only in the title |
| `trade:…` | Export and import records | HS code, country, port, month | Sums are made by the tool |
| browse `indicators` | Newest headline values of Indonesia or a province | A first look, and the way to the table behind them | Rounded; take the figure from the table |
| `pub:`, `brs:`, `news:` | Documents | Method, concepts, context | Figures in sentences can be wrong; use the tables |

Prefer a dynamic table for a time series. Use the yearbook when the region has no dynamic table or when a kecamatan is
needed. Do not splice two sources into one series unless they agree in the years they share.

## National or regional website

Every BPS office publishes its own tables. A ref names the office: `0000` is the head office, `3500` a province,
`3578` a city.

- One value per province: search `Indonesia`.
- Inflation of one city: the head office has tables with all cities. Search "150 kabupaten/kota" for 2024 on and
  "90 kota" for the price index of 2020 to 2023.
- One value per regency or city: search the province first, then the head office. The two can differ in update date.
- Kecamatan or kelurahan: search the regency, usually in its yearbook.
- `region: all` searches every office. Useful to learn how BPS words an indicator.
- Look on both levels before you call a table the newest one. The head office can hold a table that ended years ago
  while the province still updates its own, and the other way round. A warning names tables whose newest figures are
  three or more years old.
- Browse `publications`, `press_releases`, `news` or `infographics` lists documents of one office by words in the title.
  Infographics are pictures; take figures from the table or press release behind them.

Several regencies share a name with a city, for example Kabupaten Bandung (3204) and Kota Bandung (3273). In tables the
regency usually appears without the word "Kabupaten". Check the code, not only the name.

A name is matched by whole words. When a warning says how a name was read, or which rows are not included although the name
is in them, check that against the question. If both readings are possible, ask, or give both with their full names.

## Search that works

- Use the words of BPS, in Indonesian: "persentase penduduk miskin", not "poverty rate"; "tingkat pengangguran
  terbuka", not "jobless".
- Start with two to four words. Add "menurut kabupaten/kota", "triwulanan" or "2022=100" to separate versions.
- Every word has to match. Spell out abbreviations: "produk domestik regional bruto", not "PDRB".
- When BPS finds no table with all the words, the result lists the tables of that region with the most similar titles
  instead, and a warning says so. Possibly none of them fits: check title, unit and notes, and say so if nothing does.
  A search for documents is repeated with fewer words, and a warning names the words used.
- If you know what is measured but not its title, look it up with `concept`. The note names the main national tables.
- If a search is empty or noisy, browse: `subjects`, then `tables` with the subject id or title, or `yearbook` with words from
  the title.
- The list is ordered by BPS, not by fitness. A later result can be the better table.

## Reading a result

- `years` are the years with an entry. A year can still be empty for some rows or months; those appear under `empty`
  or as null. Get the figures before planning a design around the years.
- `code` in a dynamic table identifies a row of that table. Regional tables often number their rows 1, 2, 3; only
  four-digit codes such as 3204 are BPS region codes. Join tables by region name unless both have those.
- Without years only the latest year is returned. `start_year` alone runs to the latest year.
- `truncated: true` means there is more. Narrow the filter, page on, or save the dataset. Never summarise a truncated
  table as if it were complete.
- **Highest, lowest, ranking.** Set `sort` to `highest` or `lowest`. All rows are then ordered before the list is cut,
  and totals are left out. A table with several levels also needs `level`: `province`, `regency_or_city`, `regency`, `city`
  or `district`. Fix one year, and one category and period, so that rows differ in the region only. Mention the regions
  that a warning lists as left out or without a figure. Trade and static tables cannot be sorted this way.
- Rows that are no regions, such as sectors, goods or countries, often hold groups and their parts in one list (ASEAN and
  Malaysia, Industri Pengolahan and Industri Makanan). A ranking leaves out only a row whose name says that it is the total,
  and names it. Rows that may stand for several others, such as PDRB or TOTAL AFRICA, stay in the list, and the warning
  names them. Decide which rows are of one kind, and compare only those.
- In national tables many regencies and cities of Papua stand under their old and their new code (9435 and 9606 are both
  Intan Jaya). A warning says so. Rankings count each region once; do the same in your own counts and averages.
- `accessed_at` is when BPS gave the answer, also when it came from the local cache. Figures
  are reused for up to an hour, lists and census data for up to a day, the list of all tables of a region for a week.
- Several rows with the same name are different places, for example a district and the regency it lies in. Tell them
  apart by `code`.
- A warning about a figure "larger than its total" points to an error in the BPS table. Leave that figure out, say so,
  and look for the right one in another table or the publication.
- A warning about figures "not in the same unit" means that BPS changed the scale between two years and kept the old
  label. Do not use such a series before comparing it with another table.

## Trade

BPS offers HS records for recent years only: 2023 to 2026 when this was checked in December 2026. For a longer series
look for a table of exports or imports by commodity group instead.

Look up HS codes first. A two-digit chapter is often wider than the question: 09 holds tea and spices too, while the
heading 0901 is coffee. Chapters and longer codes cannot be mixed in one request, and codes change between HS editions,
which breaks a long series. Port totals say where goods crossed the border, not where they were produced:
exports through a port in one province can come from another. The current year is incomplete.

A country without records gives an error, not a zero and not a similar name. BPS spells some countries its own way:
Tiongkok, Fed Russia, Israil, and Kongo beside Rep. Congo. `bps_lookup` with `country` lists them.

## When nothing fits

Stop when two more searches with other words, one at the level above, bring no new table. Answer with what exists, for
example the figure of the province, and say plainly at which level or for which year BPS has none. More searches with
the same words will not find it. Typical reasons:

- The level is too fine. Many survey indicators are not representative below the regency.
- The year is not published yet, or the survey did not run.
- The variable exists only in microdata, which BPS provides through its own service on request.
- The topic belongs to another agency, for example a ministry or Bank Indonesia. Point there, and do not present its
  figures as BPS data.

Through this tool the glossary and the KBLI and KBKI classifications were not reachable when it was built, because the
BPS service answered with errors. Definitions can still come from table descriptions and publications.

## Reading a publication

A document result holds the abstract and the public page, not the text. For a definition, a method or a survey month in the
publication itself, get the document with its download link, ask the user before downloading the PDF, and read only the
chapter that is needed. If that is not possible, give the user the public page and name the chapter to look for. Until
then the point stays open; an abstract does not settle it.

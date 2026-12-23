# Citing BPS data

## Contents
- [A table](#a-table)
- [Publications and press releases](#publications-and-press-releases)
- [In the text](#in-the-text)
- [IEEE](#ieee)
- [Under tables and figures](#under-tables-and-figures)
- [What must not appear](#what-must-not-appear)

The patterns follow APA 7, the style that JSTAR and many Indonesian campuses use. For numbered citations see
[IEEE](#ieee). If the campus or journal has its own guide, that guide wins. The patterns below are forms to fill in, not real references.

## A table

Each result contains a finished `citation`:

```
Badan Pusat Statistik Provinsi PROVINCE. (YEAR). TITLE AS PUBLISHED. Diakses D MONTH YYYY, dari URL
```

- **Author:** the office that publishes the table, not always the head office.
- **Year:** the year of the last update, not the year of the data. Without a date it is `t.t.` (*tanpa tahun*), in
  English `n.d.`
- **Title:** as BPS writes it, in italics in the reference list.
- **Access date:** always, because tables are revised in place. Use the day the data was fetched (`accessed_at`), also if
  the text is written later.
- **URL:** `page_url`. Census data link to the census page and trade data to the export and import page, since these have
  no page per table; the citation names the census, and HS codes have to be added so that a reader can repeat the query.

For Mendeley, Zotero or EndNote, save the dataset and import the `.ris` file. Results of documents hold the same under
`ris`; write it to a file that ends in `.ris`. After importing, check that the office stands as one name, not as a surname
with initials.

Several sources of one office and year get letters: 2026a, 2026b, in the order of the reference list.

## Publications and press releases

```
Badan Pusat Statistik. (YEAR). TITLE (Katalog NUMBER). URL
Badan Pusat Statistik. (YEAR, D MONTH). TITLE [Berita resmi statistik]. URL
```

The `citation` of a document result follows this. These documents stay as released, so no access date is needed. Cite a document only for what was read in it, with the page for a
figure or a definition. An abstract supports no more than what the abstract says.

## In the text

First mention: (Badan Pusat Statistik [BPS], 2026). After that: (BPS, 2026). Use one form throughout. Name the office if
several offices are cited: (BPS Provinsi Jawa Tengah, 2026).

Always name the period of the data in the sentence, because the year in brackets is only the year of publication:

> Persentase penduduk miskin di PROVINSI pada Maret TAHUN sebesar ANGKA persen (BPS Provinsi PROVINSI, TAHUN TERBIT).

## IEEE

For ASKS and other journals with numbered citations. The `citation` in a result is APA, so rebuild it from the same fields:

```
[1] Badan Pusat Statistik, "TITLE," YEAR. Accessed: Dec. 23, 2026. [Online]. Available: URL
```

Numbers follow the order of first mention. In the text: "The poverty rate was NUMBER percent in March YEAR [1]." The period
still belongs in the sentence.

## Under tables and figures

- Unchanged: `Sumber: BPS Provinsi Jawa Tengah (2026)`
- Calculated or combined: `Sumber: BPS Provinsi Jawa Tengah (2026), diolah`

"Diolah" needs a counterpart in the method section that says what was done.

## What must not appear

- A WebAPI address. Even with the key removed, a reader cannot open it. Never one that contains a key.
- A `download_url`. It is temporary and private.
- A reference that was not opened, or a DOI that was not checked. A DOI has one prefix: `https://doi.org/10.…`.

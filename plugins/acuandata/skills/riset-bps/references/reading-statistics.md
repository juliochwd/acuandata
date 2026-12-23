# Reading official statistics correctly

Work through the points that apply before a figure is interpreted. Warnings in the results quote the BPS note that
caused them, but they are only a word search. No warning does not mean no problem.

## Is it the right number?

- **Unit.** Thousand persons, persons, percent, index and rupiah look alike in a table. If the unit is null, take it
  from the title or the notes and say so.
- **Definition.** Two tables with nearly the same title can count different people or things. Results carry the
  definition when BPS sends one, and a warning when it does not. Then look up the term with `concept`: the notes in
  [konsep/](konsep/README.md) give definition, formula, changes and pitfalls with the BPS sources. Open and cite that
  source, not the note. Do not explain a term from memory as if BPS had said it.
- **Two BPS sources disagree.** [konsep/konflik-antarsumber.md](konsep/konflik-antarsumber.md) lists known cases and
  which one to prefer. Otherwise name both.
- **Current or constant prices.** Growth of PDB or PDRB is calculated from constant prices (*harga konstan*), shares
  from current prices (*harga berlaku*). Never mix them.
- **Percent and percentage points.** From 20.88 to 19.96 percent is a fall of 0.92 percentage points, or 4.41 percent
  relative to the start. State which one is meant. In Indonesian: *poin persentase* and *persen*.
- **Denominator.** "15 percent of women" and "women are 15 percent" are different claims. Read from the title and the row
  sums which one a table shows. A share of the whole sample is not a share of a group.
- **Rate, share or count.** A large regency can have the most poor people and a low poverty rate.
- **Cumulative or single period.** Growth can be *q-to-q*, *y-on-y* or *c-to-c*, and inflation *m-to-m*, *y-to-d* or
  *y-on-y*. Compare only the same kind.

## Is the series comparable?

[konsep/pergantian-metode.md](konsep/pergantian-metode.md) lists the known breaks by year. The points below help to find
others.

- **Base year.** Index numbers and constant-price values with different base years are separate series. Titles often
  carry it, for example "(2022=100)". Do not join or subtract across base years; calculate growth within each.
- **Method or classification.** New sampling frames, questionnaires or business classifications shift the level. Look
  for a note, and for a jump in one year that hits all regions.
- **Weights.** Survey results are weighted with a population projection. When BPS switches to a new one, the level can
  move without any real change. The note may stand only in a sister table, for example the quarterly version, so
  describe those too before writing that nothing changed.
- **Boundaries.** When a regency is split, the parent loses people and area and the new one has no earlier values. New
  provinces do the same one level up. Combine parts only for counts, never by averaging rates.
- **Reference month.** Many tables give only the year although the survey is held in certain months; a warning says so.
  Survey rounds differ within the year. Compare March with March, and February with February. If a
  round did not take place, the gap stays. The month can change without a note in the table, for example in regency
  poverty rates, so check it in the publication of each period.
- **Status.** Marks such as `*` (*angka sementara*) and `**` (*angka sangat sementara*) mean that figures will still be
  revised. State the status in the text, and record the access date.

## How certain is it?

- Survey estimates have sampling error. If a relative standard error (RSE) is given, show it for small regions, and be
  careful with small differences.
- Projections and backcasts are models, not observations. Name them as such.
- An average of regency rates is not the provincial rate. Use the figure BPS publishes for the province, or weight by
  the right population.

- Small-area figures can be modelled. If the method uses the provincial trend to set regency figures, the regencies move
  together by construction. That weakens convergence tests and panel regressions on such a variable. Read how the
  figures were made before choosing the analysis.

## Is the table itself right?

Published tables contain mistakes. Three checks with code find most of them:

1. **Repeated years.** Look for two years with the same value in every row. In one provincial table,
   for example, the arrivals of January and February are the same for 2015 and 2016.
2. **Totals.** Compare the sum of months or regions with the annual or provincial table.
3. **Jumps.** Look for changes far outside the usual range, and for one that hits a single year only.

Report what was found and leave the values as published. Correcting them, or leaving them out, is the author's choice.

## Empty cells

Null means that BPS published no value, or that the tool could not read one with certainty. The flag gives the mark and
its meaning. In BPS tables `...` usually stands for "not available" and `–` for "none or zero", but the legend of the
table decides. Do not replace either with 0.

If an analysis needs complete data, the author chooses between leaving out, shortening the period, and imputing. Whatever
they choose, report the method, the number of cells and the effect.

## Two BPS tables disagree

Compare in this order: unit, base year, reference month, coverage, status, date of last update. Usually one of them
explains it. If none does, report both with their sources and use the one with the clearer documentation.

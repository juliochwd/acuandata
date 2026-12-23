# Choosing and checking a method

The question and the structure of the data decide, not the popularity of a method. State the reason in the manuscript.

## Which family

| Question | Data | Usual choice | Minimum to report |
|---|---|---|---|
| What is the situation, how did it develop? | Any | Descriptive tables and graphs | Units, periods, comparisons on the same basis |
| What goes along with an indicator across regions and years? | Several units, several periods | Panel regression | Choice between common, fixed and random effects with tests; standard errors robust to clustering |
| What goes along with it in one year? | One period, enough units | Linear regression | Assumption checks; a province has only 4 to 38 regencies and cities, which allows very few variables |
| What goes along with a yes/no or ranked status? | Microdata | Logistic regression | Reference categories, odds ratios with intervals, survey weights |
| Which regions are alike? | Several indicators, one period | Cluster analysis | Standardisation, choice of the number of clusters, validation, profiles |
| What comes next? | Long regular series | Exponential smoothing or SARIMA | Hold-out test, comparison with a naive forecast, intervals |
| What is the value in small areas? | Survey plus auxiliary variables | Small area estimation | Direct estimates and RSE next to the model |
| Do neighbours influence each other? | Regions with a map | Spatial regression | Weight matrix, test for spatial dependence |

One year of data for the regencies of a province is a cross-section, not a panel. A panel needs the same units over several periods.
Calling results causal needs a design that supports it; otherwise write "berhubungan dengan", not "memengaruhi".

## Before estimating

1. Count units, periods and observations with code. Report the same numbers everywhere.
2. Check gaps, base years, boundary changes and units ([reading-statistics.md](reading-statistics.md)).
3. Look at the data: minimum, maximum, outliers, trends. An impossible value is usually a unit or a join problem.
4. Do not put an index and its components into the same model. The IPM already contains life expectancy, schooling and
   expenditure.
5. Write the null hypothesis and the significance level of every test before seeing the result.

## Mistakes that get published

Check the draft against each of these. All of them occur in published articles.

| Mistake | How to catch it |
|---|---|
| A share of the whole sample is read as a share of a group, which can reverse the conclusion | Write the denominator next to every percentage and cross-check with a second table |
| The conclusion has the opposite direction of the estimate | List every finding with sign and size, then compare results, abstract and conclusion |
| A small p-value of an assumption test is read as "assumption met" | Compare with the null hypothesis written beforehand |
| Significance is tested on synthetic data such as SMOTE | Balance classes only for prediction, and test on the original sample |
| Multicollinearity is dismissed although VIF is high (1/VIF of 0.056 is a VIF of 18) | Print VIF and the threshold together |
| Numbers in the text differ from the table, or a region name is wrong | Generate sentences and tables from the same data file |
| Percentages do not add up to 100 | Sum rows and columns with code |
| Percent and percentage points are confused | Recalculate every change |
| "Not significant" is reported as proof that there is no difference, or one method is called best although the test found none | Write "no evidence of a difference" and let the conclusion follow the test |
| A value outside what the measure allows, such as a VIF below 1, or a lost decimal mark | Check every column against its possible range |
| The range of a map class is quoted as the range of the results | Take minimum and maximum from the data |
| Empty years are filled with another year, and then change or convergence is tested | Test only on published values |
| A lag coefficient is tested against 0 although convergence means a test against 1 | Write the null hypothesis that fits the question |
| A coefficient "per unit" is read as "per percent", or a fit measure in the wrong direction | Write unit and direction next to each measure |
| Counts disagree ("ten regencies", then eleven names) | Count lists with code |
| p shown as 0.000 | Write "< 0,001" |
| A cited work does not support the sentence | Open it and find the passage |

## Reproducible

Saving a dataset writes four files: `.csv` for programs, `.xlsx` for Excel, `.ris` for the reference manager, and
`.source.json` with the origin. Never edit them by hand, and let one script go from the CSV to every table and figure.
Report software and version. Editors may ask for data and code.

- **Excel:** open the `.xlsx`. It shows 43,74 where Excel is set to Indonesian and 43.74 where it is set to English. An
  Excel set to Indonesian can misread the CSV, which uses commas between columns and points in numbers.
- **SPSS, Stata, EViews, jamovi, JASP:** import the `.xlsx`, sheet `Data`.
- **Python and R:** read the CSV, with region codes as text:

```
pandas.read_csv("data.csv", dtype={"code": str})
read.csv("data.csv", colClasses = c(code = "character"), check.names = FALSE)
```

Empty cells are missing values. Do not turn them into zero.

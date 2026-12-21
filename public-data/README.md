# Counting authors and deposited references

[Read Scientometrics in R](https://cttir.github.io/scientometrics-in-r/) · [R script](analysis.R) · [Results](results.csv)

We selected eight articles used in the two imaging volumes and retrieved the DOI records on 21 December 2026. Each point represents one work. Look at the two papers by Hao and colleagues. The longer author list belongs to the paper with fewer deposited references. The year separates the two records in this small example, whereas the DOI identifies them across editions.

![Counting authors and deposited references](comparison.png)

| First | Year | Authors | References |
| --- | --- | --- | --- |
| Pau | 2010 | 5 | 7 |
| Eling | 2020 | 4 | 21 |
| Righelli | 2022 | 9 | 42 |
| Hao | 2023 | 11 | 121 |
| Hao | 2021 | 25 | 90 |
| Shen | 2015 | 6 | 126 |
| Satija | 2015 | 5 | 50 |
| Damond | 2019 | 11 | 48 |

The vertical axis counts references deposited with Crossref. It gives no information about how often later papers cite the work. A publisher can update the reference list after publication. The year follows the published field, which may precede the issue date. The eight works constitute a reading list. They offer little basis for estimating habits across a field.

[Download the frozen records](records.csv) or [repeat the queries](refresh.R) with jsonlite. The latter writes a separate file so that changes remain visible.

## Repeat the calculation

Open the public-data directory of a [local copy](https://github.com/CTTIR/scientometrics-in-r/archive/refs/heads/main.zip) of this book in R. The script writes the figure and the unrounded results in the working directory. Keep a copy of the session information when comparing versions.

```r
source("analysis.R")
sessionInfo()
```

## Data and methods

- [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/). Bibliographic metadata deposited by publishers, retrieved by DOI.
- [Pau et al. (2010) · 10.1093/bioinformatics/btq046](https://doi.org/10.1093/bioinformatics/btq046)
- [Eling et al. (2020) · 10.1093/bioinformatics/btaa1061](https://doi.org/10.1093/bioinformatics/btaa1061)
- [Righelli et al. (2022) · 10.1093/bioinformatics/btac299](https://doi.org/10.1093/bioinformatics/btac299)
- [Hao et al. (2023) · 10.1038/s41587-023-01767-y](https://doi.org/10.1038/s41587-023-01767-y)
- [Hao et al. (2021) · 10.1016/j.cell.2021.04.048](https://doi.org/10.1016/j.cell.2021.04.048)
- [Shen et al. (2015) · 10.1101/gr.193789.115](https://doi.org/10.1101/gr.193789.115)
- [Satija et al. (2015) · 10.1038/nbt.3192](https://doi.org/10.1038/nbt.3192)
- [Damond et al. (2019) · 10.1016/j.cmet.2018.11.014](https://doi.org/10.1016/j.cmet.2018.11.014)
- [R Core Team](https://www.R-project.org/). R 4.6.2. See also the references in the linked data documentation.

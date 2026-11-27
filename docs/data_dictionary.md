# Data dictionary – table `publications` (data/output.db)

One row = one scientific work with at least one KBTU author. Source: OpenAlex API.

| Column | SQLite type | Kind | Description | Example |
|---|---|---|---|---|
| work_id | TEXT (PK) | id | OpenAlex work id | W2124574502 |
| doi | TEXT | id | DOI without `https://doi.org/`, NULL if missing | 10.4310/mrl.2005.v12.n5.a9 |
| title | TEXT | text | title of the work | Longitudinal KAM-cocycles… |
| publication_year | INTEGER | date/time | year of publication | 2005 |
| publication_date | TEXT | date/time | full date, YYYY-MM-DD | 2005-01-01 |
| type | TEXT | categorical | article, conference paper, book chapter, preprint, review… | article |
| language | TEXT | categorical | 2-letter language code, "unknown" if missing | en |
| is_oa | INTEGER | categorical | 1 = open access, 0 = not | 1 |
| oa_status | TEXT | categorical | gold, green, hybrid, bronze, diamond, closed | bronze |
| cited_by_count | INTEGER | numerical | how many times the work was cited | 20 |
| referenced_works_count | INTEGER | numerical | how many works it cites | 15 |
| authors_count | INTEGER | numerical | number of authors | 2 |
| countries_count | INTEGER | numerical | number of different author countries | 2 |
| field | TEXT | categorical | research field of the main topic, "Unknown" if missing | Mathematics |
| domain | TEXT | categorical | big domain (Physical / Social / Life / Health Sciences) | Physical Sciences |
| source_name | TEXT | categorical | journal / conference / repository name | Mathematical Research Letters |
| source_type | TEXT | categorical | journal, conference, repository, book series… | journal |
| is_retracted | INTEGER | categorical | 1 if retracted | 0 |
| updated_date | TEXT | date/time | when OpenAlex last updated the record | 2026-11-24 14:10:38 |
| years_since_pub | INTEGER | numerical (derived) | current year − publication year + 1 | 22 |
| citations_per_year | REAL | numerical (derived) | cited_by_count / years_since_pub | 0.91 |
| log_citations | REAL | numerical (derived) | ln(1 + cited_by_count) | 3.045 |
| is_international | INTEGER | categorical (derived) | 1 if authors from more than one country | 1 |
| citation_level | TEXT | categorical (derived) | 0, 1-9, 10-49, 50+ | 10-49 |

Other files in `data/`:

- `raw_data.json` – original API response (not changed)
- `raw_data.csv` – flattened raw data, what the producer sends
- `consumed_data.csv` – what the consumer received
- `valid_data.csv` / `invalid_records.csv` – Pandera result (invalid file has an `errors` column)
- `clean_data.csv` – after cleaning
- `summary_by_field.csv`, `pivot_year_oa.csv`, `year_oa_long.csv` – groupby / pivot / melt results
- `pipeline_summary.json` – record counts of every stage

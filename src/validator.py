# Step 3: validate consumed data with Pandera (before cleaning)
from datetime import date

import pandas as pd
import pandera.pandas as pa
from pandera.errors import SchemaErrors

from src.config import CONSUMED_CSV, VALID_CSV, INVALID_CSV

# work types that exist in OpenAlex
WORK_TYPES = ["article", "conference-paper", "book-chapter", "preprint", "review", "dataset",
              "software", "erratum", "report", "other", "supplementary-materials", "book-review",
              "conference-abstract", "paratext", "book", "peer-review", "data-paper",
              "dissertation", "editorial", "letter", "standard", "retraction"]
OA_STATUSES = ["gold", "green", "hybrid", "bronze", "diamond", "closed"]


def date_matches_year(df):
    # publication_date and publication_year should say the same year
    years = pd.to_datetime(df["publication_date"], errors="coerce").dt.year
    same = years == df["publication_year"]
    # empty dates are already caught by other rules, so here I skip them
    return same.fillna(True).astype(bool)


schema = pa.DataFrameSchema(
    {
        # 1. id is required, unique and looks like W12345
        "work_id": pa.Column(str, pa.Check.str_matches(r"^W\d+$"), nullable=False, unique=True),
        # 2. every publication needs a title
        "title": pa.Column(str, pa.Check.str_length(min_value=1), nullable=False),
        # 3. KBTU was founded in 2001, so nothing earlier makes sense
        "publication_year": pa.Column("Int64", pa.Check.in_range(2001, date.today().year), nullable=False),
        # 4. must be a real date (2025-02-30 is not) and not in the future
        "publication_date": pa.Column(str, [
            pa.Check(lambda s: pd.to_datetime(s, errors="coerce").notna(), error="not a real date"),
            pa.Check(lambda s: ~(pd.to_datetime(s, errors="coerce") > pd.Timestamp.today()), error="date in the future"),
        ], nullable=False),
        # 5. allowed categories
        "type": pa.Column(str, pa.Check.isin(WORK_TYPES, error="unknown work type")),
        "oa_status": pa.Column(str, pa.Check.isin(OA_STATUSES, error="unknown oa status")),
        # 6. counts can't be negative, and a paper has at least one author
        "cited_by_count": pa.Column(int, pa.Check.ge(0)),
        "referenced_works_count": pa.Column(int, pa.Check.ge(0)),
        "authors_count": pa.Column(int, pa.Check.ge(1)),
        # 7. language is a 2-letter code like "en", "ru", "kk"
        "language": pa.Column(str, pa.Check.str_length(2, 2), nullable=True),
    },
    # 8. custom rule that compares two columns
    checks=pa.Check(date_matches_year, error="publication_date year != publication_year"),
    strict=False,
)


def make_test_records(df):
    # 3 broken records made on purpose to check that the schema really catches errors
    base = df.iloc[0].to_dict()
    test1 = {**base, "work_id": "W000000001", "title": "TEST RECORD 1",
             "publication_year": 1990, "publication_date": "2020-05-01", "type": "blog-post"}
    test2 = {**base, "work_id": "W000000002", "title": "TEST RECORD 2",
             "cited_by_count": -5, "authors_count": 0, "oa_status": "free"}
    test3 = {**base, "work_id": "TEST-3", "title": "TEST RECORD 3",
             "publication_date": "2025-02-30", "language": "english"}
    tests = pd.DataFrame([test1, test2, test3])
    tests["is_test"] = True
    return tests


def run():
    df = pd.read_csv(CONSUMED_CSV, dtype={"publication_year": "Int64"})
    df["is_test"] = False
    print(f"[Validator] {len(df)} records received from Kafka")

    df = pd.concat([df, make_test_records(df)], ignore_index=True)
    print(f"[Validator] added 3 test records -> checking {len(df)} rows")

    try:
        schema.validate(df, lazy=True)  # lazy=True collects all errors, not just the first
        errors = pd.DataFrame()
    except SchemaErrors as err:
        errors = err.failure_cases

    invalid = df.iloc[0:0].copy()
    if not errors.empty:
        errors = errors.dropna(subset=["index"]).copy()
        errors["index"] = errors["index"].astype(int)
        # the row-level check is reported once for every column, keep only one line
        row_level = errors["schema_context"] == "DataFrameSchema"
        errors.loc[row_level, "column"] = "row"
        errors.loc[row_level, "failure_case"] = "year and date don't match"
        errors = errors.drop_duplicates(subset=["index", "column", "check"])
        # one readable line per error, then join them per row
        errors["problem"] = (errors["column"].fillna("row").astype(str) + " -> " +
                             errors["check"].astype(str) + " (value: " +
                             errors["failure_case"].fillna("missing").astype(str) + ")")
        problems = errors.groupby("index")["problem"].apply("; ".join)
        invalid = df.loc[problems.index].copy()
        invalid["errors"] = problems

    # strategy: bad rows are moved to a separate file (quarantine) and don't go further
    valid = df.drop(index=invalid.index)
    valid = valid[~valid["is_test"]].drop(columns="is_test")
    schema.validate(valid)  # should pass without errors now

    invalid.to_csv(INVALID_CSV, index=False)
    valid.to_csv(VALID_CSV, index=False)

    real_invalid = int((~invalid["is_test"]).sum())
    print(f"[Validator] valid: {len(valid)}, invalid: {len(invalid)} "
          f"({real_invalid} real + {int(invalid['is_test'].sum())} test records)")
    for _, row in invalid.iterrows():
        print(f"   {row['work_id']}: {row['errors']}")
    return len(valid), real_invalid


if __name__ == "__main__":
    run()

# Step 4: clean and transform the valid data with pandas and NumPy
import numpy as np
import pandas as pd

from src.config import VALID_CSV, CLEAN_CSV, DATA_DIR

CURRENT_YEAR = pd.Timestamp.today().year


def handle_missing(df):
    print("[Cleaner] missing values before:")
    missing = df.isna().sum()
    print(missing[missing > 0].to_string())

    # text columns: fill with "Unknown" so they still show up in groupby
    df["field"] = df["field"].fillna("Unknown")
    df["domain"] = df["domain"].fillna("Unknown")
    df["source_name"] = df["source_name"].fillna("Unknown source")
    df["source_type"] = df["source_type"].fillna("unknown")
    df["language"] = df["language"].fillna("unknown")
    # doi is an identifier, I can't make it up, so it stays empty (NULL in db)
    return df


def fix_text(df):
    # remove extra spaces inside titles ("A  new   method" -> "A new method")
    df["title"] = df["title"].str.strip().str.replace(r"\s+", " ", regex=True)
    df["source_name"] = df["source_name"].str.strip()
    df["language"] = df["language"].str.lower().str.strip()
    df["oa_status"] = df["oa_status"].str.lower().str.strip()
    # "conference-paper" -> "conference paper", looks nicer on charts
    df["type"] = df["type"].str.replace("-", " ").str.strip()
    df["doi"] = df["doi"].str.replace("https://doi.org/", "", regex=False).str.lower()
    return df


def remove_duplicates(df):
    before = len(df)
    df = df.drop_duplicates(subset="work_id")  # same id twice (shouldn't happen after validation)
    exact = before - len(df)

    # OpenAlex sometimes has the same paper twice (preprint + article, translation, versions)
    # so same title + same year = same work, I keep the one with more citations
    df["title_key"] = df["title"].str.lower().str.replace(r"[^a-zа-я0-9]", "", regex=True)
    df = df.sort_values("cited_by_count", ascending=False)
    df = df.drop_duplicates(subset=["title_key", "publication_year"], keep="first")
    df = df.drop(columns="title_key").sort_values("publication_date")
    print(f"[Cleaner] duplicates removed: {exact} by id, {before - exact - len(df)} by title+year")
    return df


def fix_types(df):
    df["publication_date"] = pd.to_datetime(df["publication_date"])
    df["updated_date"] = pd.to_datetime(df["updated_date"], format="ISO8601")
    df["publication_year"] = df["publication_year"].astype(int)
    for col in ["cited_by_count", "referenced_works_count", "authors_count", "countries_count"]:
        df[col] = df[col].astype(int)
    df["is_oa"] = df["is_oa"].astype(bool)
    df["is_retracted"] = df["is_retracted"].astype(bool)
    return df


def add_numpy_columns(df):
    # how many years the paper has been out (at least 1 so I don't divide by 0)
    age = np.maximum(CURRENT_YEAR - df["publication_year"].to_numpy() + 1, 1)
    df["years_since_pub"] = age
    df["citations_per_year"] = np.round(df["cited_by_count"].to_numpy() / age, 2)
    # citations are very skewed, log makes them easier to compare
    df["log_citations"] = np.round(np.log1p(df["cited_by_count"].to_numpy()), 3)
    df["is_international"] = np.where(df["countries_count"] > 1, 1, 0)
    df["citation_level"] = np.select(
        [df["cited_by_count"] == 0, df["cited_by_count"] < 10, df["cited_by_count"] < 50],
        ["0", "1-9", "10-49"],
        default="50+",
    )
    print(f"[Cleaner] NumPy: mean citations {np.mean(df['cited_by_count']):.2f}, "
          f"median {np.median(df['cited_by_count']):.0f}, std {np.std(df['cited_by_count']):.2f}, "
          f"95th percentile {np.percentile(df['cited_by_count'], 95):.0f}")
    return df


def summaries(df):
    # filtering with several conditions: open access journal articles from the last 5 years with 10+ citations
    recent_oa_hits = df[(df["type"] == "article") & (df["is_oa"]) &
                        (df["publication_year"] >= CURRENT_YEAR - 5) & (df["cited_by_count"] >= 10)]
    print(f"[Cleaner] filter: {len(recent_oa_hits)} open access articles since {CURRENT_YEAR - 5} with 10+ citations")

    # groupby: stats per research field
    by_field = (df.groupby("field")
                  .agg(works=("work_id", "count"),
                       mean_citations=("cited_by_count", "mean"),
                       median_citations=("cited_by_count", "median"),
                       oa_share=("is_oa", "mean"),
                       avg_authors=("authors_count", "mean"))
                  .round(2)
                  .sort_values("works", ascending=False))
    by_field.to_csv(DATA_DIR / "summary_by_field.csv")
    print("[Cleaner] top 5 fields:")
    print(by_field.head(5).to_string())

    # reshaping: pivot_table -> years as rows, open access status as columns
    oa_pivot = df.pivot_table(index="publication_year", columns="oa_status",
                              values="work_id", aggfunc="count", fill_value=0)
    oa_pivot.to_csv(DATA_DIR / "pivot_year_oa.csv")
    # melt it back to long format (handy for seaborn)
    oa_long = oa_pivot.reset_index().melt(id_vars="publication_year",
                                          var_name="oa_status", value_name="works")
    oa_long.to_csv(DATA_DIR / "year_oa_long.csv", index=False)
    print(f"[Cleaner] pivot table shape {oa_pivot.shape}, melted back to {oa_long.shape}")


def run():
    df = pd.read_csv(VALID_CSV)
    print(f"[Cleaner] {len(df)} valid records loaded")
    df = handle_missing(df)
    df = fix_text(df)
    df = remove_duplicates(df)
    df = fix_types(df)
    df = add_numpy_columns(df)
    summaries(df)
    df.to_csv(CLEAN_CSV, index=False)
    print(f"[Cleaner] {len(df)} clean records saved to {CLEAN_CSV.name}")
    return len(df)


if __name__ == "__main__":
    run()

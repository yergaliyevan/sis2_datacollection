# Step 5: store clean data in SQLite
import sqlite3

import pandas as pd

from src.config import CLEAN_CSV, DB_PATH

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS publications (
    work_id                TEXT PRIMARY KEY,   -- OpenAlex id, can't repeat
    doi                    TEXT,
    title                  TEXT NOT NULL,
    publication_year       INTEGER NOT NULL,
    publication_date       TEXT NOT NULL,
    type                   TEXT NOT NULL,
    language               TEXT,
    is_oa                  INTEGER,            -- sqlite has no boolean, 1/0
    oa_status              TEXT,
    cited_by_count         INTEGER CHECK (cited_by_count >= 0),
    referenced_works_count INTEGER,
    authors_count          INTEGER CHECK (authors_count >= 1),
    countries_count        INTEGER,
    field                  TEXT,
    domain                 TEXT,
    source_name            TEXT,
    source_type            TEXT,
    is_retracted           INTEGER,
    updated_date           TEXT,
    years_since_pub        INTEGER,
    citations_per_year     REAL,
    log_citations          REAL,
    is_international       INTEGER,
    citation_level         TEXT
)
"""

# INSERT OR IGNORE = if work_id is already in the table, skip this row
INSERT = """
INSERT OR IGNORE INTO publications VALUES
(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

COLUMNS = ["work_id", "doi", "title", "publication_year", "publication_date", "type", "language",
           "is_oa", "oa_status", "cited_by_count", "referenced_works_count", "authors_count",
           "countries_count", "field", "domain", "source_name", "source_type", "is_retracted",
           "updated_date", "years_since_pub", "citations_per_year", "log_citations",
           "is_international", "citation_level"]


def load(df):
    # convert NaN to None so sqlite saves NULL
    df = df[COLUMNS].astype(object).where(df[COLUMNS].notna(), None)
    df["is_oa"] = df["is_oa"].astype(int)
    df["is_retracted"] = df["is_retracted"].astype(int)
    rows = list(df.itertuples(index=False, name=None))

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(CREATE_TABLE)
        before = conn.execute("SELECT COUNT(*) FROM publications").fetchone()[0]
        conn.executemany(INSERT, rows)
        conn.commit()
        after = conn.execute("SELECT COUNT(*) FROM publications").fetchone()[0]
    print(f"[Loader] rows before: {before}, inserted now: {after - before}, rows after: {after}")
    return after


def verify():
    queries = {
        "total rows": "SELECT COUNT(*) FROM publications",
        "duplicate work_id": "SELECT COUNT(*) FROM (SELECT work_id FROM publications GROUP BY work_id HAVING COUNT(*) > 1)",
        "rows with NULL title or year": "SELECT COUNT(*) FROM publications WHERE title IS NULL OR publication_year IS NULL",
        "year range": "SELECT MIN(publication_year) || ' - ' || MAX(publication_year) FROM publications",
        "total citations": "SELECT SUM(cited_by_count) FROM publications",
    }
    with sqlite3.connect(DB_PATH) as conn:
        print("[Loader] verification queries:")
        for name, sql in queries.items():
            print(f"   {name}: {conn.execute(sql).fetchone()[0]}")
        top = pd.read_sql("""
            SELECT type, COUNT(*) AS works, ROUND(AVG(cited_by_count), 2) AS avg_citations
            FROM publications GROUP BY type ORDER BY works DESC LIMIT 5""", conn)
        print(top.to_string(index=False))


def run():
    df = pd.read_csv(CLEAN_CSV)
    print(f"[Loader] {len(df)} clean records to load into {DB_PATH.name}")
    stored = load(df)
    return stored


if __name__ == "__main__":
    # running it twice to show that the second time nothing new is added
    print("--- first load ---")
    run()
    print("--- second load (same data) ---")
    run()
    verify()

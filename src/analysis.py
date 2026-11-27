# Step 6: EDA and charts, data is taken from the SQLite database
import sqlite3

import matplotlib
matplotlib.use("Agg")  # save charts to files, no window needed
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from src.config import DB_PATH, FIGURES_DIR

BLUE = "#2a78d6"
COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]


def load_from_db():
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql("SELECT * FROM publications", conn)
    df["publication_date"] = pd.to_datetime(df["publication_date"])
    return df


def describe(df):
    print(f"[EDA] shape: {df.shape}")
    print("[EDA] data types:")
    print(df.dtypes.value_counts().to_string())
    print("[EDA] numeric stats:")
    num_cols = ["cited_by_count", "referenced_works_count", "authors_count", "countries_count", "citations_per_year"]
    print(df[num_cols].describe().round(2).to_string())
    print("[EDA] languages:", df["language"].value_counts().head(4).to_dict())
    print(f"[EDA] open access share: {df['is_oa'].mean():.1%}")
    print(f"[EDA] international collaborations: {df['is_international'].mean():.1%}")
    print("[EDA] citation levels:", df["citation_level"].value_counts().to_dict())

    # same filter as the boxplot: articles up to 2024, new ones had no time to get cited
    articles = df[(df["type"] == "article") & (df["publication_year"] <= 2024)]
    intl = articles.groupby("is_international")["cited_by_count"].agg(["count", "mean", "median"])
    print("[EDA] articles 2005-2024, local (0) vs international (1):")
    print(intl.round(2).to_string())


def plot_per_year(df):
    counts = df["publication_year"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(counts.index, counts.values, color=BLUE)
    ax.set_title("KBTU publications per year (2026 is not finished yet)")
    ax.set_xlabel("Publication year")
    ax.set_ylabel("Number of works")
    ax.set_xticks(counts.index)
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "1_works_per_year.png", dpi=150)
    plt.close(fig)


def plot_fields(df):
    top = (df[df["field"] != "Unknown"].groupby("field")
           .agg(works=("work_id", "count"), mean_citations=("cited_by_count", "mean"))
           .sort_values("works", ascending=False).head(10))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    ax1.barh(top.index, top["works"], color=BLUE)
    ax1.set_title("Number of works")
    ax1.set_xlabel("Works")
    ax2.barh(top.index, top["mean_citations"], color=BLUE)
    ax2.set_title("Average citations per work")
    ax2.set_xlabel("Citations")
    ax1.invert_yaxis()
    fig.suptitle("Top 10 research fields at KBTU")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "2_top_fields.png", dpi=150)
    plt.close(fig)


def plot_open_access(df):
    recent = df[df["publication_year"] >= 2015]
    pivot = recent.pivot_table(index="publication_year", columns="oa_status",
                               values="work_id", aggfunc="count", fill_value=0)
    order = ["closed", "diamond", "gold", "green", "hybrid", "bronze"]
    shares = pivot[order].div(pivot.sum(axis=1), axis=0) * 100
    ax = shares.plot(kind="bar", stacked=True, figsize=(10, 5), color=COLORS, width=0.8)
    ax.set_title("Open access status of KBTU works by year (%)")
    ax.set_xlabel("Publication year")
    ax.set_ylabel("Share of works, %")
    ax.legend(title="OA status", bbox_to_anchor=(1.01, 1), loc="upper left")
    ax.tick_params(axis="x", rotation=0)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "3_open_access_by_year.png", dpi=150)
    plt.close()


def plot_collaboration(df):
    articles = df[(df["type"] == "article") & (df["publication_year"] <= 2024)].copy()
    articles["collaboration"] = articles["is_international"].map({0: "Only Kazakhstan", 1: "International"})
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.boxplot(data=articles, x="collaboration", y="log_citations", hue="collaboration",
                palette=[COLORS[0], COLORS[1]], legend=False, ax=ax)
    ax.set_title("Citations of articles: local vs international teams (2005-2024)")
    ax.set_xlabel("")
    ax.set_ylabel("log(1 + citations)")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "4_collaboration_citations.png", dpi=150)
    plt.close(fig)


def run():
    FIGURES_DIR.mkdir(exist_ok=True)
    df = load_from_db()
    describe(df)
    plot_per_year(df)
    plot_fields(df)
    plot_open_access(df)
    plot_collaboration(df)
    print(f"[EDA] 4 charts saved to {FIGURES_DIR.name}/")


if __name__ == "__main__":
    run()

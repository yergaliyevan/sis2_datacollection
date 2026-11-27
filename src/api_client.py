# Step 1: collect KBTU publications from the OpenAlex API
import json
import time

import pandas as pd
import requests

from src.config import API_URL, KBTU_ID, PAGE_SIZE, OPENALEX_EMAIL, DATA_DIR, RAW_JSON, RAW_CSV

# only the fields I need, makes responses smaller
FIELDS = ("id,doi,title,publication_year,publication_date,type,language,open_access,"
          "cited_by_count,referenced_works_count,authorships,countries_distinct_count,"
          "primary_topic,primary_location,is_retracted,updated_date")


def get_page(page_number):
    params = {
        "filter": f"institutions.id:{KBTU_ID}",
        "per_page": PAGE_SIZE,
        "page": page_number,
        "sort": "publication_date:asc",  # fixed order so pages don't mix
        "select": FIELDS,
    }
    if OPENALEX_EMAIL:
        params["mailto"] = OPENALEX_EMAIL

    # try 3 times before giving up
    for attempt in range(1, 4):
        try:
            response = requests.get(API_URL, params=params, timeout=30)
            if response.status_code == 200:
                return response.json()
            print(f"  got status {response.status_code}, attempt {attempt}")
        except requests.exceptions.RequestException as e:
            print(f"  request error (attempt {attempt}): {e}")
        time.sleep(3)
    raise RuntimeError("API is not responding, try again later")


def collect_all():
    # go page by page (200 works each) until I have everything
    works = []
    page_number = 1
    while True:
        page = get_page(page_number)
        works.extend(page["results"])
        total = page["meta"]["count"]
        print(f"  page {page_number}: got {len(works)} / {total} works")
        if not page["results"] or len(works) >= total:
            break
        page_number += 1
        time.sleep(0.2)  # small pause to be nice to the API
    return works


def flatten(works):
    # the json is nested, so I take the useful parts into one flat row per work
    rows = []
    for w in works:
        topic = w.get("primary_topic") or {}
        location = w.get("primary_location") or {}
        source = location.get("source") or {}
        open_access = w.get("open_access") or {}
        rows.append({
            "work_id": w["id"].replace("https://openalex.org/", ""),
            "doi": w.get("doi"),
            "title": w.get("title"),
            "publication_year": w.get("publication_year"),
            "publication_date": w.get("publication_date"),
            "type": w.get("type"),
            "language": w.get("language"),
            "is_oa": open_access.get("is_oa"),
            "oa_status": open_access.get("oa_status"),
            "cited_by_count": w.get("cited_by_count"),
            "referenced_works_count": w.get("referenced_works_count"),
            "authors_count": len(w.get("authorships") or []),
            "countries_count": w.get("countries_distinct_count"),
            "field": (topic.get("field") or {}).get("display_name"),
            "domain": (topic.get("domain") or {}).get("display_name"),
            "source_name": source.get("display_name"),
            "source_type": source.get("type"),
            "is_retracted": w.get("is_retracted"),
            "updated_date": w.get("updated_date"),
        })
    return pd.DataFrame(rows)


def run():
    print("[API] collecting KBTU works from", API_URL)
    DATA_DIR.mkdir(exist_ok=True)
    works = collect_all()

    # keep the original response as it is, before any changes
    with open(RAW_JSON, "w", encoding="utf-8") as f:
        json.dump(works, f, ensure_ascii=False)

    df = flatten(works)
    df.to_csv(RAW_CSV, index=False)
    print(f"[API] collected {len(df)} records, saved to {RAW_JSON.name} and {RAW_CSV.name}")
    return len(df)


if __name__ == "__main__":
    run()

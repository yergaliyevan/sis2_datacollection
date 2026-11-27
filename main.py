# runs the whole pipeline step by step
# API -> Kafka producer -> Kafka consumer -> Pandera -> cleaning -> SQLite (x2) -> EDA
import json
import sqlite3

from src import api_client, producer, consumer, validator, cleaner, loader, analysis
from src.config import DB_PATH, DATA_DIR


def db_snapshot():
    # count + a couple of sums, if these don't change the data didn't change
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            "SELECT COUNT(*), SUM(cited_by_count), SUM(authors_count) FROM publications").fetchone()


def main():
    print("\n===== 1. API collection =====")
    collected = api_client.run()

    print("\n===== 2. Kafka =====")
    published = producer.run()
    consumed = consumer.run()
    if consumed == 0:
        print("Consumer got nothing, stopping here")
        return

    print("\n===== 3. Validation =====")
    valid, invalid = validator.run()

    print("\n===== 4. Cleaning =====")
    cleaned = cleaner.run()

    print("\n===== 5. SQLite (loading 2 times) =====")
    loader.run()
    first = db_snapshot()
    stored = loader.run()
    second = db_snapshot()
    print(f"after 1st load: {first}, after 2nd load: {second}")
    print("idempotency OK" if first == second else "WARNING: data changed after 2nd load!")
    loader.verify()

    print("\n===== 6. EDA =====")
    analysis.run()

    summary = {
        "collected_from_api": collected,
        "published_to_kafka": published,
        "consumed_from_kafka": consumed,
        "valid_records": valid,
        "invalid_records_real": invalid,
        "test_records_rejected": 3,
        "after_cleaning": cleaned,
        "stored_in_sqlite": stored,
        "second_load_changed_data": first != second,
    }
    print("\n===== PIPELINE SUMMARY =====")
    for key, value in summary.items():
        print(f"{key:28} {value}")
    with open(DATA_DIR / "pipeline_summary.json", "w") as f:
        json.dump(summary, f, indent=2)


if __name__ == "__main__":
    main()

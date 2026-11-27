# Step 2b: Kafka consumer - reads messages from the topic and saves them to csv
import json

import pandas as pd
from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable

from src.config import KAFKA_SERVER, TOPIC_NAME, CONSUMER_GROUP, CONSUMED_CSV, END_MESSAGE


def run():
    try:
        consumer = KafkaConsumer(
            TOPIC_NAME,
            bootstrap_servers=KAFKA_SERVER,
            group_id=CONSUMER_GROUP,
            auto_offset_reset="earliest",  # first run reads the topic from the beginning
            enable_auto_commit=False,      # I commit manually after saving the file
            consumer_timeout_ms=15000,     # stop if nothing comes for 15 seconds
        )
    except NoBrokersAvailable:
        print(f"[Consumer] ERROR: no Kafka broker at {KAFKA_SERVER}. Is Kafka running?")
        raise

    print(f"[Consumer] listening to '{TOPIC_NAME}'...")
    records = []
    bad_messages = 0
    got_end = False

    for message in consumer:
        try:
            data = json.loads(message.value.decode("utf-8"))  # bytes -> dict
        except (json.JSONDecodeError, UnicodeDecodeError):
            bad_messages += 1
            continue

        if data.get("type") == END_MESSAGE:
            got_end = True
            print(f"[Consumer] got end message (producer sent {data['total']})")
            break
        records.append(data)

    if not got_end:
        print("[Consumer] no end message, stopped because of timeout")

    if records:
        pd.DataFrame(records).to_csv(CONSUMED_CSV, index=False)
        consumer.commit()  # save the position so next run doesn't read the same messages
        print(f"[Consumer] consumed: {len(records)}, bad messages: {bad_messages}")
        print(f"[Consumer] saved to {CONSUMED_CSV.name}")
    else:
        print("[Consumer] nothing new in the topic, run the producer first")

    consumer.close()
    return len(records)


if __name__ == "__main__":
    run()

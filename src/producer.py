# Step 2a: Kafka producer - reads collected records and sends them to the topic
import json

import pandas as pd
from kafka import KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import KafkaError, NoBrokersAvailable, TopicAlreadyExistsError

from src.config import KAFKA_SERVER, TOPIC_NAME, RAW_CSV, END_MESSAGE


def create_topic():
    # create the topic if it doesn't exist yet
    admin = KafkaAdminClient(bootstrap_servers=KAFKA_SERVER)
    try:
        admin.create_topics([NewTopic(name=TOPIC_NAME, num_partitions=1, replication_factor=1)])
        print(f"[Producer] topic '{TOPIC_NAME}' created")
    except TopicAlreadyExistsError:
        print(f"[Producer] topic '{TOPIC_NAME}' already exists")
    finally:
        admin.close()


def run():
    df = pd.read_csv(RAW_CSV, dtype={"publication_year": "Int64"})  # Int64 keeps years as 2021, not 2021.0
    # to_json turns NaN into null, so the json is valid
    records = json.loads(df.to_json(orient="records"))
    print(f"[Producer] {len(records)} records loaded from {RAW_CSV.name}")

    try:
        create_topic()
        producer = KafkaProducer(
            bootstrap_servers=KAFKA_SERVER,
            key_serializer=lambda k: k.encode("utf-8"),
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),  # dict -> json bytes
            acks="all",
            retries=3,
        )
    except NoBrokersAvailable:
        print(f"[Producer] ERROR: no Kafka broker at {KAFKA_SERVER}. Is Kafka running?")
        raise

    sent = 0
    failed = 0
    for record in records:
        try:
            future = producer.send(TOPIC_NAME, key=record["work_id"], value=record)
            future.get(timeout=10)  # wait for broker to confirm
            sent += 1
        except KafkaError as e:
            failed += 1
            print(f"[Producer] failed to send {record['work_id']}: {e}")

    # special last message so the consumer knows when to stop
    producer.send(TOPIC_NAME, key="END", value={"type": END_MESSAGE, "total": sent}).get(timeout=10)
    producer.flush()
    producer.close()

    print(f"[Producer] published: {sent}, failed: {failed}")
    return sent


if __name__ == "__main__":
    run()

# SIS2 – KBTU Research Publications Pipeline

I collect all scientific works where at least one author is from KBTU (Kazakh-British Technical University) from the **OpenAlex API**, send them through **Apache Kafka**, check them with **Pandera**, clean them with **pandas/NumPy**, save them to **SQLite** and do some **EDA**.

Main questions: how fast is KBTU research growing, which fields publish the most and get cited the most, how much is open access, and do international teams get more citations.

## Requirements

- Python 3.11 or newer
- Docker Desktop (for Kafka), **or** Kafka 4.x downloaded from kafka.apache.org (needs Java 17+)
- Internet connection (for the API)

## 1. Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Start Kafka

**Option A – Docker (easiest)**

```bash
docker compose up -d
docker ps                        # container "kafka" should be Up
```

**Option B – without Docker** (inside the unpacked `kafka_2.13-4.1.1` folder)

```bash
KAFKA_CLUSTER_ID="$(bin/kafka-storage.sh random-uuid)"
bin/kafka-storage.sh format --standalone -t $KAFKA_CLUSTER_ID -c config/server.properties
bin/kafka-server-start.sh config/server.properties
```

The broker runs on `localhost:9092`.

## 3. Topic

The producer creates the topic `kbtu_publications` (1 partition, replication factor 1) automatically if it doesn't exist. To create or check it by hand:

```bash
# Docker
docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic kbtu_publications --partitions 1 --replication-factor 1
docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic kbtu_publications
```

## 4. API

Endpoint: `https://api.openalex.org/works`. No API key needed. Parameters I use:

| parameter | value |
|---|---|
| filter | `institutions.id:I171571821` (KBTU) |
| per_page | 200 |
| page | 1, 2, 3 … |
| sort | `publication_date:asc` |
| select | only the fields I need |

Optional: `export OPENALEX_EMAIL=you@mail.com` (see `.env.example`). Kafka address and topic can be changed with `KAFKA_SERVER` and `KAFKA_TOPIC`.

## 5. Run

**Whole pipeline in one command:**

```bash
python main.py
```

**Or step by step (same order):**

```bash
python -m src.api_client     # 1. API -> data/raw_data.json + data/raw_data.csv
python -m src.producer       # 2. raw records -> Kafka topic
python -m src.consumer       # 3. Kafka topic -> data/consumed_data.csv
python -m src.validator      # 4. Pandera -> data/valid_data.csv + data/invalid_records.csv
python -m src.cleaner        # 5. cleaning -> data/clean_data.csv (+ summary tables)
python -m src.loader         # 6. SQLite -> data/output.db (loads twice + verification)
python -m src.analysis       # 7. EDA -> figures/*.png
```

Producer and consumer can also run in two terminals at the same time: start the consumer first, then the producer within 15 seconds. The consumer stops when it gets the `END_OF_STREAM` message (or after 15 s without messages). It uses a consumer group with committed offsets, so running the producer again and then the consumer again gives only the new messages.

## 6. Check the database

```bash
sqlite3 data/output.db
```
```sql
SELECT COUNT(*) FROM publications;
SELECT work_id, COUNT(*) FROM publications GROUP BY work_id HAVING COUNT(*) > 1;  -- should be empty
SELECT field, COUNT(*) AS works, ROUND(AVG(cited_by_count),2) FROM publications GROUP BY field ORDER BY works DESC LIMIT 10;
```

## Expected output

At the end `main.py` prints a summary (also saved to `data/pipeline_summary.json`). My run on 25.11.2026:

```
collected_from_api           2798
published_to_kafka           2798
consumed_from_kafka          2798
valid_records                2795
invalid_records_real         3
test_records_rejected        3
after_cleaning               2774
stored_in_sqlite             2774
second_load_changed_data     False
```

OpenAlex is updated every day, so on another day the numbers can be a bit different (new papers, new citations). The logic stays the same.

How to know it worked: published = consumed, valid + invalid = consumed, second SQLite load inserts 0 rows, "idempotency OK" is printed, 4 png files appear in `figures/`.

## Structure

```
main.py               runs everything
src/config.py         settings and file paths
src/api_client.py     API collection
src/producer.py       Kafka producer
src/consumer.py       Kafka consumer
src/validator.py      Pandera schema + test records
src/cleaner.py        cleaning, NumPy, groupby, pivot/melt
src/loader.py         SQLite table, loading, SQL checks
src/analysis.py       EDA and charts
docs/data_dictionary.md
data/  figures/  report/
docker-compose.yml  requirements.txt  .env.example
```

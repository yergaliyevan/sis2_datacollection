# shared settings for all scripts
import os
from pathlib import Path

# project folder (so paths work on any computer)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
FIGURES_DIR = BASE_DIR / "figures"

RAW_JSON = DATA_DIR / "raw_data.json"        # original API response, untouched
RAW_CSV = DATA_DIR / "raw_data.csv"          # flattened version of the raw data
CONSUMED_CSV = DATA_DIR / "consumed_data.csv"
VALID_CSV = DATA_DIR / "valid_data.csv"
INVALID_CSV = DATA_DIR / "invalid_records.csv"
CLEAN_CSV = DATA_DIR / "clean_data.csv"
DB_PATH = DATA_DIR / "output.db"

# OpenAlex API, works where at least one author is from KBTU
API_URL = "https://api.openalex.org/works"
KBTU_ID = "I171571821"   # KBTU id in OpenAlex
PAGE_SIZE = 200          # max allowed by OpenAlex
# optional: your email puts you in OpenAlex "polite pool" (not required)
OPENALEX_EMAIL = os.getenv("OPENALEX_EMAIL", "")

# Kafka (can be changed with environment variables if needed)
KAFKA_SERVER = os.getenv("KAFKA_SERVER", "localhost:9092")
TOPIC_NAME = os.getenv("KAFKA_TOPIC", "kbtu_publications")
CONSUMER_GROUP = "kbtu_consumer_group"
END_MESSAGE = "END_OF_STREAM"

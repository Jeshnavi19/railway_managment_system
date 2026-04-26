import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional during bootstrap
    load_dotenv = None


BASE_DIR = Path(__file__).resolve().parent.parent

if load_dotenv is not None:
    load_dotenv(BASE_DIR / ".env")


def get_mysql_config(include_database=True):
    config = {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", "root"),
    }

    database = os.getenv("MYSQL_DATABASE", "railway")
    if include_database and database:
        config["database"] = database

    return config


def get_mysql_database_name():
    return os.getenv("MYSQL_DATABASE", "railway")


def get_train_csv_path():
    return Path(
        os.getenv(
            "TRAIN_CSV_PATH",
            str(BASE_DIR / "Assets" / "Train_details.csv"),
        )
    )


def get_train_running_days_path():
    return Path(
        os.getenv(
            "TRAIN_RUNNING_DAYS_PATH",
            str(BASE_DIR / "Assets" / "Train_running_days.csv"),
        )
    )


def get_query_log_path():
    return Path(
        os.getenv(
            "QUERY_LOG_PATH",
            str(BASE_DIR / "logs" / "query.log"),
        )
    )

import logging
from pathlib import Path

import mysql.connector as con

from core.config import get_mysql_config, get_query_log_path


LOGGER_NAME = "railway_queries"
_LOGGER = None


def _get_logger():
    global _LOGGER

    if _LOGGER is not None:
        return _LOGGER

    log_path = Path(get_query_log_path())
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        handler = logging.FileHandler(log_path, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s | %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    _LOGGER = logger
    return _LOGGER


def _log_query(query, params=None, many=False):
    logger = _get_logger()
    query_text = " ".join(str(query).split())
    if many:
        logger.info("EXECUTEMANY | query=%s | params=%s", query_text, params)
    else:
        logger.info("EXECUTE | query=%s | params=%s", query_text, params)


class LoggedCursor:
    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, query, params=None):
        _log_query(query, params=params, many=False)
        return self._cursor.execute(query, params)

    def executemany(self, query, seq_params):
        params_list = list(seq_params)
        _log_query(query, params=params_list, many=True)
        return self._cursor.executemany(query, params_list)

    def __getattr__(self, name):
        return getattr(self._cursor, name)


class LoggedConnection:
    def __init__(self, connection):
        self._connection = connection

    def cursor(self, *args, **kwargs):
        return LoggedCursor(self._connection.cursor(*args, **kwargs))

    def __getattr__(self, name):
        return getattr(self._connection, name)


def get_connection(include_database=True):
    connection = con.connect(**get_mysql_config(include_database=include_database))
    return LoggedConnection(connection)

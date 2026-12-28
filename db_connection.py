import logging
import os

import mysql.connector
from mysql.connector import Error


logger = logging.getLogger(__name__)


class DatabaseConfigurationError(RuntimeError):
    """Raised when the MySQL connection settings are incomplete."""


def _connection_settings():
    settings = {
        "host": "localhost",
        "user": "root",
        "database": "MallParkingDB",
        "port": 3306,
    }

    try:
        import streamlit as st
    except ImportError:
        st = None

    if st is not None:
        try:
            settings.update(dict(st.secrets.get("mysql", {})))
        except FileNotFoundError:
            pass

    environment_settings = {
        "host": "MYSQL_HOST",
        "user": "MYSQL_USER",
        "password": "MYSQL_PASSWORD",
        "database": "MYSQL_DATABASE",
        "port": "MYSQL_PORT",
    }
    for setting, environment_name in environment_settings.items():
        value = os.getenv(environment_name)
        if value is not None:
            settings[setting] = value

    if not settings.get("password"):
        raise DatabaseConfigurationError(
            "Set MYSQL_PASSWORD or configure the [mysql] Streamlit secrets section."
        )

    try:
        settings["port"] = int(settings["port"])
    except (TypeError, ValueError) as error:
        raise DatabaseConfigurationError("MySQL port must be an integer.") from error

    return settings


def get_connection():
    """Create a MySQL connection from environment variables or Streamlit secrets."""
    settings = _connection_settings()

    try:
        return mysql.connector.connect(**settings)
    except Error:
        logger.exception("MySQL database connection failed.")
        raise
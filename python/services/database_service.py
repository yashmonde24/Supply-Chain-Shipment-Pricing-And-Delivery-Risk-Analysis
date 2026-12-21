import os
from urllib.parse import unquote, urlparse

import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


def _read_value(key: str) -> str | None:
    try:
        if key in st.secrets:
            value = st.secrets[key]
            if value is not None and str(value).strip():
                return str(value).strip()

        for section in ("neon", "database", "connections"):
            if section in st.secrets and key in st.secrets[section]:
                value = st.secrets[section][key]
                if value is not None and str(value).strip():
                    return str(value).strip()
    except Exception:
        pass

    env_value = os.getenv(key)
    if env_value is not None and env_value.strip():
        return env_value.strip()

    return None


def _parse_port(raw_port: str | None) -> int:
    if raw_port is None:
        return 5432

    cleaned = raw_port.strip()
    if not cleaned or cleaned.lower() in ("none", "null"):
        return 5432

    try:
        return int(cleaned)
    except ValueError as exc:
        raise ValueError("DB_PORT must be a valid integer.") from exc


@st.cache_resource
def get_engine():
    raw_url = (
        _read_value("NEON_DB_URL")
        or _read_value("DATABASE_URL")
        or _read_value("NEON_DATABASE_URL")
    )

    if raw_url:
        normalized_url = raw_url.replace("postgresql+psycopg2://", "postgresql://", 1)
        parsed = urlparse(normalized_url)

        if not parsed.hostname or not parsed.username or not parsed.path:
            raise ValueError("NEON_DB_URL is missing host, username, or database name.")

        db_user = unquote(parsed.username)
        db_password = unquote(parsed.password or "")
        db_host = parsed.hostname
        db_port = parsed.port or 5432
        db_name = unquote(parsed.path.lstrip("/"))
    else:
        required_variables = ["DB_USER", "DB_PASSWORD", "DB_HOST", "DB_NAME"]
        values = {key: _read_value(key) for key in required_variables}
        missing = [key for key, val in values.items() if not val]

        if missing:
            raise EnvironmentError(
                f"Missing database configuration. Set NEON_DB_URL in Streamlit Secrets "
                f"or provide: {', '.join(missing)}"
            )

        db_user = values["DB_USER"]
        db_password = values["DB_PASSWORD"]
        db_host = values["DB_HOST"]
        db_name = values["DB_NAME"]
        db_port = _parse_port(_read_value("DB_PORT"))

    sslmode = _read_value("DB_SSLMODE") or (
        "require" if "neon.tech" in db_host else "prefer"
    )

    engine_url = URL.create(
        drivername="postgresql+psycopg2",
        username=db_user,
        password=db_password,
        host=db_host,
        port=db_port,
        database=db_name,
    )

    connect_args: dict[str, object] = {
        "connect_timeout": 10,
        "sslmode": sslmode,
    }
    if "-pooler." not in db_host:
        connect_args["options"] = "-c statement_timeout=30000"

    return create_engine(
        engine_url,
        pool_pre_ping=True,
        pool_size=3,
        max_overflow=2,
        pool_recycle=1800,
        connect_args=connect_args,
    )
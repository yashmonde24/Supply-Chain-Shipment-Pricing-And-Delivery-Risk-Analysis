import os
import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


@st.cache_resource
def get_engine():

    required_variables = [
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
        "DB_NAME"
    ]

    missing = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing:
        raise EnvironmentError(
            f"Missing database variables: {', '.join(missing)}"
        )

    db_port = os.getenv("DB_PORT", "5432").strip()

    if db_port.lower() in ("none", "null", ""):
        db_port = "5432"

    try:
        db_port = int(db_port)
    except ValueError:
        raise ValueError("DB_PORT must be a valid integer.")
    
    database_url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=db_port,
        database=os.getenv("DB_NAME")
    )

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=3,
        max_overflow=2,
        pool_recycle=1800,
        connect_args={
            "connect_timeout": 10,
            "options": "-c statement_timeout=30000"
        }
    )

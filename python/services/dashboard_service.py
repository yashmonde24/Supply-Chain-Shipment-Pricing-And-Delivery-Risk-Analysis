# This file handles database access, filtering, KPI calculations, and chart data. Keeping database operations separate from Streamlit makes the application easier to maintain.
import re
import pandas as pd
from services.database_service import get_engine
from sqlalchemy import (MetaData, Table, select, func, and_, case )
from services.database_service import get_engine

# Column name mapping
COLUMN_CANDIDATES = {
    "country": [
        "country",
        "customer country"
    ],

    "shipment_mode": [
        "shipment mode",
        "shipping mode",
        "shipment_mode"
    ],

    "vendor": [
        "vendor",
        "vendor name"
    ],

    "freight_cost": [
        "freight cost (usd)",
        "freight cost",
        "freight_cost",
        "freight_cost_usd"
    ],

    "scheduled_date": [
        "scheduled delivery date",
        "scheduled_delivery_date"
    ],

    "delivered_date": [
        "delivered to client date",
        "delivered_date",
        "delivery date"
    ],

    "shipment_date": [
        "pq first sent to client date",
        "po sent to vendor date",
        "order date",
        "shipment date"
    ]
}


def normalize_name(name):

    return re.sub(
        r"[^a-z0-9]",
        "",
        name.lower()
    )


def get_column_mapping(table):

    available_columns = {
        normalize_name(column.name): column
        for column in table.columns
    }

    mapping = {}

    for field, candidates in COLUMN_CANDIDATES.items():

        for candidate in candidates:

            normalized = normalize_name(candidate)

            if normalized in available_columns:

                mapping[field] = available_columns[normalized]
                break

    return mapping

# Database initialization
def get_dashboard_table():

    import ai_data_assistant as assistant

    metadata = MetaData()

    engine = get_engine()

    table = Table(
        assistant.TABLE_NAME,
        metadata,
        autoload_with=engine
    )

    return engine, table


# Filter conditions
def build_filters( mapping, country=None, shipment_mode=None, start_date=None, end_date=None):

    conditions = []

    if country and "country" in mapping:
        conditions.append(
            mapping["country"] == country
        )

    if shipment_mode and "shipment_mode" in mapping:
        conditions.append(
            mapping["shipment_mode"] == shipment_mode
        )

    # Select available date column
    date_column = None

    for column_name in (
        "delivered_date",
        "scheduled_date",
        "shipment_date"
    ):
        if column_name in mapping:
            date_column = mapping[column_name]
            break

    if date_column is not None:

        if start_date:
            conditions.append(
                date_column >= start_date
            )

        if end_date:
            conditions.append(
                date_column < (
                    pd.Timestamp(end_date) +
                    pd.Timedelta(days=1)
                )
            )

    return conditions

# Filter options
def get_filter_options(engine, table, mapping):

    options = {
        "countries": [],
        "shipment_modes": []
    }

    if "country" in mapping:

        query = (
            select(mapping["country"])
            .distinct()
            .where(mapping["country"].is_not(None))
            .order_by(mapping["country"])
        )

        options["countries"] = pd.read_sql(
            query,
            engine
        ).iloc[:, 0].tolist()

    if "shipment_mode" in mapping:

        query = (
            select(mapping["shipment_mode"])
            .distinct()
            .where(mapping["shipment_mode"].is_not(None))
            .order_by(mapping["shipment_mode"])
        )

        options["shipment_modes"] = pd.read_sql(
            query,
            engine
        ).iloc[:, 0].tolist()

    return options


# KPI calculations
def get_kpis(engine, table, mapping, conditions):
    query = select(
        func.count().label("total_shipments")
    ).select_from(table)

    if conditions:
        query = query.where(and_(*conditions))

    if "freight_cost" in mapping:
        query = query.add_columns(
            func.sum(mapping["freight_cost"]).label("total_freight_cost")
        )

    has_on_time_col = "is_on_time" in mapping
    has_dates = "scheduled_date" in mapping and "delivered_date" in mapping

    if has_on_time_col:
        is_on_time = mapping["is_on_time"]
        query = query.add_columns(
            func.sum(case((is_on_time == "YES", 1), else_=0)).label("on_time_shipments"),
            func.count(is_on_time).label("evaluated_shipments"),
        )
    elif has_dates:
        scheduled = mapping["scheduled_date"]
        delivered = mapping["delivered_date"]
        evaluated_cond = and_(delivered.is_not(None), scheduled.is_not(None))
        query = query.add_columns(
            func.sum(
                case((and_(evaluated_cond, delivered <= scheduled), 1), else_=0)
            ).label("on_time_shipments"),
            func.sum(case((evaluated_cond, 1), else_=0)).label("evaluated_shipments"),
        )

    row = pd.read_sql(query, engine).iloc[0]

    total_shipments = int(row["total_shipments"] or 0)
    total_freight = (
        float(row["total_freight_cost"] or 0)
        if "freight_cost" in mapping
        else None
    )

    if "on_time_shipments" in row.index:
        on_time = int(row["on_time_shipments"] or 0)
        evaluated = int(row["evaluated_shipments"] or 0)
        on_time_percentage = (on_time / evaluated * 100) if evaluated else 0.0
    else:
        on_time_percentage = None

    return {
        "total_shipments": total_shipments,
        "total_freight_cost": total_freight,
        "on_time_percentage": on_time_percentage,
    }


# Chart data
def get_grouped_data(
    engine,
    table,
    group_column,
    conditions,
    metric_column=None
):

    if metric_column is None:

        query = (
            select(
                group_column,
                func.count().label("shipment_count")
            )
            .select_from(table)
        )

    else:

        query = (
            select(
                group_column,
                func.sum(metric_column).label("metric_value")
            )
            .select_from(table)
        )

    query = query.where(
        and_(
            group_column.is_not(None),
            *conditions
        )
    )

    query = query.group_by(group_column)

    if metric_column is None:

        query = query.order_by(
            func.count().desc()
        )

    else:

        query = query.order_by(
            func.sum(metric_column).desc()
        )

    return pd.read_sql(query, engine)



# Main dashboard function
def load_dashboard_data(
    country=None,
    shipment_mode=None,
    start_date=None,
    end_date=None
):

    engine, table = get_dashboard_table()

    mapping = get_column_mapping(table)

    conditions = build_filters(
        mapping,
        country,
        shipment_mode,
        start_date,
        end_date
    )

    filters = get_filter_options(
        engine,
        table,
        mapping
    )

    kpis = get_kpis(
        engine,
        table,
        mapping,
        conditions
    )

    charts = {}

    if "country" in mapping:

        charts["country"] = get_grouped_data(
            engine,
            table,
            mapping["country"],
            conditions
        )

    if (
        "shipment_mode" in mapping
        and "freight_cost" in mapping
    ):

        charts["freight_by_mode"] = get_grouped_data(
            engine,
            table,
            mapping["shipment_mode"],
            conditions,
            mapping["freight_cost"]
        )

    if (
        "vendor" in mapping
        and "freight_cost" in mapping
    ):

        charts["vendor"] = get_grouped_data(
            engine,
            table,
            mapping["vendor"],
            conditions,
            mapping["freight_cost"]
        )

    return {
        "kpis": kpis,
        "filters": filters,
        "charts": charts,
        "mapping": list(mapping.keys())
    }
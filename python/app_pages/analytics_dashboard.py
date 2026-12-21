import streamlit as st
import plotly.express as px
from services.dashboard_service import load_dashboard_data


@st.cache_data(ttl=300, show_spinner=False)
def get_cached_dashboard_data(country=None, shipment_mode=None):

    return load_dashboard_data(
        country=country,
        shipment_mode=shipment_mode
    )

def render_dashboard():

    st.title("Supply Chain Analytics Dashboard")

    st.caption(
        "Monitor shipment volume, delivery performance "
        "and freight costs."
    )


    # Load filter options
    try:

        initial_data = get_cached_dashboard_data()

        filters = initial_data["filters"]

    except Exception as e:

        st.error(f"Unable to load dashboard data: {e}")
        return


    # Sidebar filters
    st.sidebar.markdown("### Dashboard filters")

    countries = ["All"] + filters["countries"]

    shipment_modes = ["All"] + filters["shipment_modes"]

    selected_country = st.sidebar.selectbox(
        "Country",
        countries
    )

    selected_mode = st.sidebar.selectbox(
        "Shipment mode",
        shipment_modes
    )


    # Load filtered data
    try:

        data = get_cached_dashboard_data(
                country=(
                    None if selected_country == "All"
                    else selected_country
                ),

                shipment_mode=(
                    None if selected_mode == "All"
                    else selected_mode
                )
            )

    except Exception as e:

        st.error(f"Dashboard calculation failed: {e}")
        return

    kpis = data["kpis"]


    # KPI cards
    st.markdown("### Key performance indicators")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total shipments",
        f"{kpis['total_shipments']:,}"
    )

    if kpis["total_freight_cost"] is not None:

        col2.metric(
            "Total freight cost",
            f"${kpis['total_freight_cost']:,.2f}"
        )

    else:

        col2.metric(
            "Total freight cost",
            "Column unavailable"
        )

    if kpis["on_time_percentage"] is not None:

        col3.metric(
            "On-time delivery",
            f"{kpis['on_time_percentage']:.2f}%"
        )

    else:

        col3.metric(
            "On-time delivery",
            "Column unavailable"
        )

    st.divider()


    # Charts
    charts = data["charts"]

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("### Shipments by country")

        country_data = charts.get("country")

        if country_data is not None and not country_data.empty:

            fig = px.bar(
                country_data.head(10),
                x="country",
                y="shipment_count",
                labels={
                    "country": "Country",
                    "shipment_count": "Shipments"
                }
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        else:

            st.info("Country data is unavailable.")

    with col2:

        st.markdown("### Freight cost by shipment mode")

        mode_data = charts.get("freight_by_mode")

        if mode_data is not None and not mode_data.empty:

            fig = px.bar(
                mode_data,
                x=mode_data.columns[0],
                y="metric_value",
                labels={
                    mode_data.columns[0]: "Shipment mode",
                    "metric_value": "Freight cost"
                }
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        else:

            st.info("Freight cost by shipment mode is unavailable.")


    # Vendor analysis
    st.markdown("### Top 10 vendors by freight cost")

    vendor_data = charts.get("vendor")

    if vendor_data is not None and not vendor_data.empty:

        fig = px.bar(
            vendor_data.head(10),
            x=vendor_data.columns[0],
            y="metric_value",
            labels={
                vendor_data.columns[0]: "Vendor",
                "metric_value": "Freight cost"
            }
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    else:

        st.info("Vendor freight data is unavailable.")

    # Refresh 
    if st.button("Refresh dashboard"):

        get_cached_dashboard_data.clear()

        st.rerun()
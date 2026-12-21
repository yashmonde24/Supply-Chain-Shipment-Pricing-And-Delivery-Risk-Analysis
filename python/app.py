import streamlit as st
from components.styles import load_css
from utils.logger import get_logger
from app_pages.chat_assistant import render_chat_page
from app_pages.analytics_dashboard import render_dashboard
from app_pages.about import render_about
import textwrap

# LOAD CUSTOM CSS
load_css()

# PAGE CONFIGURATION
st.set_page_config(
    page_title="Supply Chain AI Assistant",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# SIDEBAR NAVIGATION
with st.sidebar:

    st.markdown("## SUPPLY CHAIN AI")

    st.caption("Intelligent Data Analytics")

    st.divider()

    st.markdown("### Navigation")

    pages = [
        "Chat Assistant",
        "Analytics Dashboard",
        "About"
    ]

    if "active_page" not in st.session_state:
        st.session_state.active_page = "Chat Assistant"

    selected_page = st.radio(
        "Navigate",
        pages,
        key="active_page",
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("### Data Assistant")

    st.caption(
        "Ask questions about shipments, "
        "vendors, delivery and freight costs."
    )



# PAGE ROUTING
if selected_page == "Chat Assistant":

    render_chat_page()

elif selected_page == "Analytics Dashboard":

    render_dashboard()

elif selected_page == "About":

    render_about()
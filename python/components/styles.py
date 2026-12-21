import streamlit as st


def load_css():

    st.markdown(
        """
        <style>

        /* =====================================================
           1. COLOR SYSTEM
        ===================================================== */

        :root {
            --primary: #172337;
            --primary-light: #24364F;

            --accent: #B89575;
            --accent-light: #D5B99A;

            --background: #F5F6F8;
            --surface: #FFFFFF;

            --text-primary: #1E293B;
            --text-secondary: #64748B;
            --text-muted: #94A3B8;

            --border: #E2E8F0;

            --success: #15803D;
            --warning: #D97706;
            --danger: #DC2626;
            --info: #2563EB;
        }


        /* =====================================================
           2. MAIN APPLICATION
        ===================================================== */

        .stApp {
            background-color: var(--background);
            color: var(--text-primary);
            font-family: "Segoe UI", sans-serif;
        }

        .main .block-container {
            max-width: 1400px;
            padding: 2rem 2.5rem 3rem 2.5rem;
        }

        [data-testid="stHeader"] {
            background-color: transparent;
        }

        [data-testid="stToolbar"] {
            right: 1rem;
        }


        /* =====================================================
           3. TYPOGRAPHY
        ===================================================== */

        h1 {
            color: var(--primary) !important;
            font-size: 32px !important;
            font-weight: 700 !important;
            letter-spacing: -0.5px;
        }

        h2 {
            color: var(--primary) !important;
            font-size: 25px !important;
            font-weight: 650 !important;
        }

        h3 {
            color: var(--primary) !important;
            font-size: 20px !important;
            font-weight: 600 !important;
        }

        p {
            color: var(--text-secondary);
            line-height: 1.7;
        }

        .stCaption {
            color: var(--text-muted) !important;
            font-size: 13px;
        }

        .stMarkdown {
            color: var(--text-primary);
        }


        /* =====================================================
           4. SIDEBAR
        ===================================================== */

        [data-testid="stSidebar"] {
            background-color: var(--primary);
            border-right: 1px solid #26364B;
        }

        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1.5rem;
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
            color: #FFFFFF !important;
        }

        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] .stCaption {
            color: #CBD5E1 !important;
        }

        [data-testid="stSidebar"] hr {
            border-color: #34445A;
            margin-top: 1.2rem;
            margin-bottom: 1.2rem;
        }

        /* Sidebar radio navigation */

        [data-testid="stSidebar"] .stRadio label {
            color: #E2E8F0 !important;
            font-size: 14px;
            font-weight: 500;
        }

        [data-testid="stSidebar"] .stRadio label:hover {
            color: var(--accent-light) !important;
        }

        [data-testid="stSidebar"] .stRadio div[role="radiogroup"] {
            gap: 8px;
        }


        /* =====================================================
           5. CONTENT CARDS
        ===================================================== */

        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
        }

        .welcome-card {
            background-color: var(--surface);
            padding: 30px;
            border-radius: 14px;
            border: 1px solid var(--border);
            margin-top: 20px;
            margin-bottom: 20px;
        }

        .welcome-heading {
            color: var(--primary);
            font-size: 26px;
            font-weight: 700;
        }

        .welcome-description {
            color: var(--text-secondary);
            font-size: 15px;
            line-height: 1.8;
        }

        .section-heading {
            color: var(--primary);
            font-size: 20px;
            font-weight: 650;
            margin-top: 25px;
            margin-bottom: 15px;
        }


        /* =====================================================
           6. KPI / METRIC CARDS
        ===================================================== */

        [data-testid="stMetric"] {
            background-color: var(--surface);
            padding: 22px;
            border: 1px solid var(--border);
            border-radius: 12px;
            transition: border-color 0.2s ease;
        }

        [data-testid="stMetric"]:hover {
            border-color: var(--accent);
        }

        [data-testid="stMetricLabel"] {
            color: var(--text-secondary) !important;
            font-size: 14px;
            font-weight: 500;
        }

        [data-testid="stMetricValue"] {
            color: var(--primary) !important;
            font-size: 27px;
            font-weight: 700;
        }

        [data-testid="stMetricDelta"] {
            font-size: 13px;
        }


        /* =====================================================
           7. BUTTONS
        ===================================================== */

        .stButton > button {
            background-color: var(--surface);
            color: var(--primary);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 8px 18px;
            font-weight: 600;
            min-height: 40px;
            transition: all 0.2s ease;
        }

        .stButton > button:hover {
            background-color: var(--primary);
            color: #FFFFFF;
            border-color: var(--primary);
        }

        .stButton > button:focus {
            box-shadow: 0 0 0 2px var(--accent-light);
        }

        /* Primary buttons */

        .stButton > button[kind="primary"] {
            background-color: var(--primary);
            color: #FFFFFF;
            border-color: var(--primary);
        }

        .stButton > button[kind="primary"]:hover {
            background-color: var(--primary-light);
            border-color: var(--primary-light);
        }


        /* =====================================================
           8. INPUT FIELDS
        ===================================================== */

        .stTextInput input,
        .stTextArea textarea,
        .stNumberInput input {
            background-color: var(--surface);
            color: var(--text-primary);
            border: 1px solid var(--border);
            border-radius: 8px;
        }

        .stTextInput input:focus,
        .stTextArea textarea:focus,
        .stNumberInput input:focus {
            border-color: var(--accent);
            box-shadow: 0 0 0 1px var(--accent);
        }

        .stSelectbox div[data-baseweb="select"] > div {
            background-color: var(--surface);
            border-color: var(--border);
            border-radius: 8px;
        }

        .stDateInput input {
            background-color: var(--surface);
            border-radius: 8px;
        }

        label {
            color: var(--text-primary);
            font-weight: 500;
        }


        /* =====================================================
           9. CHAT ASSISTANT
        ===================================================== */

        [data-testid="stChatMessage"] {
            background-color: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 15px;
            margin-bottom: 12px;
        }

        [data-testid="stChatInput"] {
            background-color: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
        }

        [data-testid="stChatInput"]:focus-within {
            border-color: var(--accent);
        }


        /* =====================================================
           10. EXPANDERS
        ===================================================== */

        [data-testid="stExpander"] {
            background-color: var(--surface);
            border: 1px solid var(--border);
            border-radius: 10px;
        }

        [data-testid="stExpander"] summary {
            color: var(--primary);
            font-weight: 600;
        }


        /* =====================================================
           11. DATA TABLES
        ===================================================== */

        [data-testid="stDataFrame"] {
            border: 1px solid var(--border);
            border-radius: 10px;
            overflow: hidden;
        }


        /* =====================================================
           12. TABS
        ===================================================== */

        .stTabs [data-baseweb="tab-list"] {
            gap: 20px;
            border-bottom: 1px solid var(--border);
        }

        .stTabs [data-baseweb="tab"] {
            color: var(--text-secondary);
            font-weight: 600;
        }

        .stTabs [aria-selected="true"] {
            color: var(--primary) !important;
            border-bottom-color: var(--accent) !important;
        }


        /* =====================================================
           13. ALERTS
        ===================================================== */

        [data-testid="stAlert"] {
            border-radius: 10px;
            border: 1px solid var(--border);
        }


        /* =====================================================
           14. DIVIDERS
        ===================================================== */

        hr {
            border-color: var(--border);
            margin-top: 20px;
            margin-bottom: 20px;
        }


        /* =====================================================
           15. CHARTS
        ===================================================== */

        [data-testid="stPlotlyChart"] {
            background-color: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 10px;
        }


        /* =====================================================
           16. FOOTER
        ===================================================== */

        .app-footer {
            text-align: center;
            color: var(--text-muted);
            font-size: 12px;
            margin-top: 45px;
            padding: 15px;
        }


        /* =====================================================
           17. RESPONSIVE LAYOUT
        ===================================================== */

        @media screen and (max-width: 768px) {

            .main .block-container {
                padding: 1rem;
            }

            h1 {
                font-size: 25px !important;
            }

            h2 {
                font-size: 21px !important;
            }

            [data-testid="stMetric"] {
                padding: 14px;
            }

        }

        </style>
        """,
        unsafe_allow_html=True
    )
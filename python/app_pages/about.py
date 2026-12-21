import streamlit as st


def render_about():

    st.title("About the Application")

    st.caption(
        "Learn about the Supply Chain Data Assistant "
        "and its underlying technology."
    )

    st.divider()

    # Application overview
    with st.container(border=True):

        st.subheader("Supply Chain Data Assistant")

        st.write(
            """
            An AI-powered analytical application that allows
            users to interact with supply chain data using
            natural language.

            Users can ask questions about shipments, vendors,
            delivery performance and freight costs.
            """
        )

    # Technology stack
    st.subheader("Technology stack")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Backend and database**")

        st.write("- Python")
        st.write("- PostgreSQL")
        st.write("- SQLAlchemy")
        st.write("- Pandas")

    with col2:
        st.markdown("**AI and application**")

        st.write("- Streamlit")
        st.write("- Gemini API")
        st.write("- SQLGlot")

    st.divider()

    # Core workflow
    st.subheader("Core workflow")

    with st.container(border=True):

        st.markdown("**01 — Natural language question**")
        st.caption("User submits a question about supply chain data.")

        st.divider()

        st.markdown("**02 — Gemini SQL generation**")
        st.caption("Gemini converts the question into an SQL query.")

        st.divider()

        st.markdown("**03 — SQL validation**")
        st.caption("The generated query is checked before execution.")

        st.divider()

        st.markdown("**04 — PostgreSQL execution**")
        st.caption("The validated query retrieves relevant records.")

        st.divider()

        st.markdown("**05 — AI-generated answer**")
        st.caption("Gemini interprets the query results and generates an answer.")

    st.divider()

    st.caption(
        "Supply Chain Analytics | AI-powered Data Assistant"
    )
import time
import streamlit as st
import pandas as pd
from services.insight_service import explain_sql

from services.feedback_service import save_feedback
from utils.logger import get_logger
import json

logger = get_logger(__name__)


# Suggested questions
SUGGESTED_QUESTIONS = {
    "Sales & Revenue": [
        "What is the total revenue generated?",
        "Which product category generates the highest revenue?"
    ],

    "Delivery Performance": [
        "What is the average delivery time?",
        "Which countries have the highest delivery delays?"
    ],

    "Vendor Analysis": [
        "Which vendors have the highest shipping costs?",
        "Who are the top 10 vendors by order volume?"
    ],

    "Shipment Analysis": [
        "What is the distribution of shipment modes?",
        "Which shipment mode has the highest average cost?"
    ]
}


# Display assistant response
def display_response(reply):

    if reply.get("error"):
        st.error(reply["error"])
        return

    if reply.get("valid") is False:

        st.warning(
            reply.get(
                "error",
                reply.get(
                    "reason",
                    "The generated SQL query failed validation."
                )
            )
        )

        if reply.get("sql"):

            with st.expander("View generated SQL"):
                st.code(reply["sql"], language="sql")

        return

    # Natural language answer
    answer = reply.get("answer")

    if answer:
        st.markdown(answer)

    # Query execution results
    data = reply.get("result")

    if isinstance(data, pd.DataFrame) and not data.empty:

        st.markdown("#### Query results")

        st.dataframe(
            data,
            width="stretch",
            hide_index=True
        )

        # CSV download
        csv_data = data.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download CSV",
            data=csv_data,
            file_name="supply_chain_results.csv",
            mime="text/csv",
            key=f"download_{reply['id']}"
        )

        # Basic automatic chart
        display_interactive_chart(
            data,
            reply["id"]
        )

    elif isinstance(data, pd.DataFrame):
        st.info("The query returned no records.")

    # Generated SQL
    if reply.get("sql"):

        display_sql_explanation(reply["sql"])

        with st.expander("View generated SQL"):

            st.code(
                reply["sql"],
                language="sql"
            )

    # Response time
    if reply.get("elapsed") is not None:
        st.caption(
            f"Response generated in {reply['elapsed']:.2f} seconds"
        )

    # Feedback
    display_feedback(reply)


# Process user question
def process_question(question):

    # Get previous conversation context
    context = get_conversation_context(
        st.session_state.messages
    )

    # Store current question
    st.session_state.messages.append({
        "role": "user",
        "text": question
    })

    try:

        import ai_data_assistant as assistant

        with st.spinner("Gemini is analysing your question..."):

            start_time = time.perf_counter()

            result = assistant.ask(
                question,
                context=context,
                verbose=False
            )

            elapsed = time.perf_counter() - start_time

        reply = {
            "id": len(st.session_state.messages),
            "question": question,
            "result": result.get("result"),
            "answer": result.get("answer"),
            "sql": result.get("sql"),
            "valid": result.get("valid"),
            "error": result.get("error"),
            "elapsed": elapsed
        }

    except Exception: # This gives users a clean message while retaining the technical traceback in your application logs.

        logger.exception(
            "Error while processing user question."
        )

        reply = {
            "id": len(st.session_state.messages),
            "error": (
                "Something went wrong while processing "
                "your question. Please try again."
            )
        }

    st.session_state.messages.append({
        "role": "assistant",
        "reply": reply
    })


# Main chat page
def render_chat_page():

    st.title("Supply Chain AI Assistant")

    st.caption(
        "Ask questions about your supply chain data using natural language."
    )

    # Initialize conversation
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Welcome section
    if not st.session_state.messages:

        st.markdown(
            """
            <div class="welcome-card">
                <h2>Welcome to your Supply Chain Data Assistant</h2>
                <p>
                    Ask questions about shipments, vendors, delivery
                    performance, revenue and logistics.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("### Try asking something")

        for category, questions in SUGGESTED_QUESTIONS.items():

            with st.expander(category, expanded=True):

                cols = st.columns(2)

                for index, question in enumerate(questions):

                    with cols[index % 2]:

                        if st.button(
                            question,
                            key=f"question_{category}_{index}",
                            width="stretch"
                        ):

                            st.session_state.pending_question = question
                            st.rerun()

    else:

        # Suggested questions after conversation starts
        with st.expander("Suggested questions"):

            for category, questions in SUGGESTED_QUESTIONS.items():

                st.markdown(f"**{category}**")

                cols = st.columns(2)

                for index, question in enumerate(questions):

                    with cols[index % 2]:

                        if st.button(
                            question,
                            key=f"followup_{category}_{index}",
                            width="stretch"
                        ):

                            st.session_state.pending_question = question
                            st.rerun()

    # This allows users to start a fresh conversation.
    with st.sidebar:

        st.markdown("### Conversation")

        if st.button(
            "New conversation",
            width="stretch"
        ):

            st.session_state.messages = []

            st.session_state.pop(
                "pending_question",
                None
            )

            st.rerun()

    # Display conversation history
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            if message["role"] == "user":
                st.markdown(message["text"])

            else:
                display_response(message["reply"])

    # Export conversation
    if st.session_state.messages:

        st.download_button(
            label="Export conversation",
            data=export_conversation(),
            file_name="supply_chain_conversation.json",
            mime="application/json"
        )
    # Chat input
    question = st.chat_input(
        "Ask a question about your supply chain data..."
    )

    # Handle suggested question or manually entered question
    if not question:
        question = st.session_state.pop(
            "pending_question",
            None
        )

    if question:
        process_question(question)
        st.rerun()

# Conversation Memory
def get_conversation_context(messages, limit=6):

    history = []

    for message in messages[-limit:]:

        if message["role"] == "user":

            history.append(
                f"User: {message['text']}"
            )

        elif message["role"] == "assistant":

            reply = message["reply"]

            answer = reply.get("answer")

            if answer:

                history.append(
                    f"Assistant: {answer}"
                )

    return "\n".join(history)

# Export Conversation 
def export_conversation():

    messages = st.session_state.get(
        "messages",
        []
    )

    export_data = []

    for message in messages:

        if message["role"] == "user":

            export_data.append({
                "role": "user",
                "message": message["text"]
            })

        else:

            reply = message["reply"]

            export_data.append({
                "role": "assistant",
                "answer": reply.get("answer"),
                "sql": reply.get("sql"),
                "error": reply.get("error")
            })

    return json.dumps(
        export_data,
        indent=4,
        ensure_ascii=False
    )


# Visualize 
def display_interactive_chart(data, response_id):

    if not isinstance(data, pd.DataFrame):
        return

    if data.empty or len(data.columns) < 2:
        return

    numeric_columns = data.select_dtypes(
        include="number"
    ).columns.tolist()

    if not numeric_columns:
        return

    categorical_columns = [
        column
        for column in data.columns
        if column not in numeric_columns
    ]

    if not categorical_columns:
        return

    with st.expander("Explore results visually"):

        col1, col2 = st.columns(2)

        with col1:

            x_column = st.selectbox(
                "Category",
                categorical_columns,
                key=f"x_{response_id}"
            )

        with col2:

            y_column = st.selectbox(
                "Measure",
                numeric_columns,
                key=f"y_{response_id}"
            )

        chart_type = st.selectbox(
            "Chart type",
            ["Bar", "Line", "Area"],
            key=f"chart_{response_id}"
        )

        import plotly.express as px

        if chart_type == "Bar":

            fig = px.bar(
                data,
                x=x_column,
                y=y_column
            )

        elif chart_type == "Line":

            fig = px.line(
                data,
                x=x_column,
                y=y_column
            )

        else:

            fig = px.area(
                data,
                x=x_column,
                y=y_column
            )

        st.plotly_chart(
            fig,
            width="stretch"
        )

# Query Explanation 
def display_sql_explanation(sql):

    if not sql:
        return

    with st.expander("Understand this SQL query"):

        explanation = explain_sql(sql)

        st.markdown(explanation)

def display_feedback(reply):

    question = reply.get("question", "")
    answer = reply.get("answer", "")

    if not answer:
        return

    feedback_key = f"feedback_{reply['id']}"

    if feedback_key not in st.session_state:

        st.session_state[feedback_key] = None

    rating = st.feedback(
        "thumbs",
        key=feedback_key
    )

    if rating is not None:

        if st.session_state.get(
            f"feedback_saved_{reply['id']}"
        ):
            return

        try:

            rating_text = (
                "positive" if rating == 1
                else "negative"
            )

            save_feedback(
                question=question,
                answer=answer,
                rating=rating_text
            )

            st.session_state[
                f"feedback_saved_{reply['id']}"
            ] = True

            st.caption("Thanks for your feedback.")

        except Exception as error:

            st.warning(
                f"Could not save feedback: {error}"
            )
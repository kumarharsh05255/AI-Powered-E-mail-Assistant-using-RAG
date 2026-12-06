
import requests
import streamlit as st
import streamlit.components.v1 as components


# FastAPI backend address
BACKEND_URL = "http://127.0.0.1:8000"


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="AI-Powered Email Assistant",
    layout="wide",
)

st.title("AI-Powered Email Assistant")


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

# Preserve application data across Streamlit reruns

if "emails" not in st.session_state:
    st.session_state["emails"] = []

if "search_results" not in st.session_state:
    st.session_state["search_results"] = None

if "view" not in st.session_state:
    st.session_state["view"] = "inbox"

if "selected_email_id" not in st.session_state:
    st.session_state["selected_email_id"] = None

if "show_analysis" not in st.session_state:
    st.session_state["show_analysis"] = False

if "reply_text" not in st.session_state:
    st.session_state["reply_text"] = ""


# --------------------------------------------------
# SIDEBAR: FETCH EMAILS
# --------------------------------------------------

st.sidebar.header("Email Controls")

email_limit = st.sidebar.number_input(
    "Emails to fetch",
    min_value=1,
    max_value=40,
    value=10,
)


# Fetch recent emails from Gmail through FastAPI
if st.sidebar.button("Fetch Recent Emails", use_container_width=True):

    try:
        with st.spinner("Fetching emails..."):

            response = requests.get(
                f"{BACKEND_URL}/emails",
                params={"limit": email_limit},
                timeout=300,
            )

            response.raise_for_status()

            emails = response.json().get("emails", [])

            st.session_state["emails"] = emails
            st.session_state["view"] = "inbox"
            st.session_state["show_analysis"] = False

            # Select the first email automatically
            st.session_state["selected_email_id"] = (
                emails[0]["id"] if emails else None
            )

            # Clear any previously generated reply
            st.session_state["reply_text"] = ""

        st.success("Emails fetched successfully.")

    except requests.RequestException as error:
        st.sidebar.error(f"Could not fetch emails: {error}")


# --------------------------------------------------
# SIDEBAR: SEMANTIC SEARCH
# --------------------------------------------------

st.sidebar.divider()
st.sidebar.header("Semantic Search")

search_query = st.sidebar.text_input(
    "Search your emails",
    placeholder="e.g. project updates",
)


if st.sidebar.button("Search", use_container_width=True):

    if not search_query.strip():
        st.sidebar.warning("Enter a search query.")

    else:
        try:
            with st.spinner("Searching emails..."):

                # Backend converts the query into an embedding
                # and searches for similar emails in ChromaDB
                response = requests.get(
                    f"{BACKEND_URL}/search-emails",
                    params={
                        "query": search_query,
                        "top_k": 5,
                    },
                    timeout=30,
                )

                response.raise_for_status()

                st.session_state["search_results"] = response.json()
                st.session_state["view"] = "search"

                # Clear the previous reply when changing views
                st.session_state["reply_text"] = ""

        except requests.RequestException as error:
            st.sidebar.error(f"Search failed: {error}")


# --------------------------------------------------
# MAIN PAGE LAYOUT
# --------------------------------------------------

# Left: Email list
# Right: Selected email and its AI features

left_column, right_column = st.columns([0.35, 0.65])


# ==================================================
# INBOX VIEW
# ==================================================

if st.session_state["view"] == "inbox":

    emails = st.session_state["emails"]

    # --------------------------------------------------
    # LEFT COLUMN: EMAIL LIST
    # --------------------------------------------------

    with left_column:

        st.subheader("Inbox")

        if not emails:
            st.info("Fetch your recent emails to get started.")

        for email in emails:

            analysis = email.get("analysis", {})

            # Display each email as a separate card
            with st.container(border=True):

                st.markdown(
                    f"**{email.get('sender', 'Unknown sender')}**"
                )

                st.caption(email.get("subject", "No Subject"))

                # Display AI-generated summary as an email preview
                st.write(
                    analysis.get(
                        "summary",
                        email.get("body", "")[:200],
                    )
                )

                st.caption(
                    f"{analysis.get('topic', '')} • "
                    f"{analysis.get('sentiment', '')}"
                )

                # Select an email for the right panel
                if st.button(
                    "Open",
                    key=f"open_{email['id']}",
                    use_container_width=True,
                ):
                    st.session_state["selected_email_id"] = email["id"]
                    st.session_state["show_analysis"] = False
                    st.session_state["reply_text"] = ""

    # --------------------------------------------------
    # RIGHT COLUMN: SELECTED EMAIL
    # --------------------------------------------------

    with right_column:

        # Find the selected email using its Gmail ID
        selected_email = next(
            (
                email
                for email in emails
                if email["id"] == st.session_state["selected_email_id"]
            ),
            None,
        )

        if selected_email:

            st.subheader("Message")

            st.markdown(f"**From:** {selected_email.get('sender', '')}")
            st.markdown(f"**Subject:** {selected_email.get('subject', '')}")
            st.caption(selected_email.get("date", ""))

            st.divider()

            # Display original HTML email
            html_body = selected_email.get("html_body", "").strip()

            if html_body:
                components.html(
                    html_body,
                    height=750,
                    scrolling=True,
                )
            else:
                st.text(selected_email.get("body", ""))

            st.divider()

            # --------------------------------------------------
            # AI EMAIL ANALYSIS
            # --------------------------------------------------

            # Analysis is generated by the backend during fetching.
            # This button displays the analysis already stored with the email.
            if st.button(
                "Analyze Email",
                use_container_width=True,
            ):
                st.session_state["show_analysis"] = True

            if st.session_state["show_analysis"]:

                analysis = selected_email.get("analysis", {})

                st.subheader("AI Email Analysis")

                st.markdown("**Summary**")
                st.write(analysis.get("summary", "Not available"))

                col1, col2 = st.columns(2)

                with col1:

                    st.markdown("**Urgency**")
                    st.write(analysis.get("urgency", "Not available"))

                    st.markdown("**Intent**")
                    st.write(analysis.get("intent", "Not available"))

                    st.markdown("**Topic**")
                    st.write(analysis.get("topic", "Not available"))

                with col2:

                    st.markdown("**Sentiment**")
                    st.write(analysis.get("sentiment", "Not available"))

                    st.markdown("**Profanity Detection**")
                    st.write(analysis.get("profanity", "Not available"))

                    st.markdown("**Unsafe Content Detection**")
                    st.write(
                        analysis.get("unsafe_content", "Not available")
                    )

            st.divider()

            # --------------------------------------------------
            # RAG: GENERATE REPLY
            # --------------------------------------------------

            st.subheader("AI Reply Assistant")

            # Generate a reply using relevant historical emails
            if st.button(
                "Generate Reply",
                use_container_width=True,
            ):

                try:
                    with st.spinner("Generating AI reply..."):

                        # Request a streamed reply from the RAG endpoint
                        response = requests.get(
                            f"{BACKEND_URL}/generate-reply/{selected_email['id']}",
                            stream=True,
                            timeout=180,
                        )

                        response.raise_for_status()

                        response.encoding = "utf-8"

                        # Read and display generated text as it arrives
                        def stream_reply():

                            for chunk in response.iter_content(
                                chunk_size=1024,
                                decode_unicode=True,
                            ):
                                if chunk:
                                    yield chunk

                        generated_reply = st.write_stream(stream_reply())

                        # Save the generated reply so it remains
                        # available in the editable text area
                        st.session_state["reply_text"] = generated_reply

                        response.close()

                except requests.RequestException as error:
                    st.error(f"Reply generation failed: {error}")

            # Allow the user to review and edit the generated reply
            reply_text = st.text_area(
                "Edit your reply before sending",
                key="reply_text",
                height=200,
                placeholder="Generate a reply or write your own...",
            )

            # --------------------------------------------------
            # SEND REPLY THROUGH GMAIL
            # --------------------------------------------------

            if st.button(
                "Send Reply",
                use_container_width=True,
            ):

                if not reply_text.strip():
                    st.warning("Please enter a reply before sending.")

                else:
                    try:
                        with st.spinner("Sending reply..."):

                            # Backend sends the reply in the original Gmail thread
                            response = requests.post(
                                f"{BACKEND_URL}/send-reply/{selected_email['id']}",
                                params={
                                    "reply_text": reply_text,
                                },
                                timeout=60,
                            )

                            response.raise_for_status()

                        st.success("Reply sent successfully!")

                        # Clear the editor after successful sending
                        st.session_state["reply_text"] = ""

                    except requests.RequestException as error:
                        st.error(f"Could not send reply: {error}")

        else:
            st.info("Select an email from the inbox.")


# ==================================================
# SEMANTIC SEARCH VIEW
# ==================================================

elif st.session_state["view"] == "search":

    results = st.session_state["search_results"] or {}

    # ChromaDB returns nested lists for query results.
    # Extract documents and metadata for the first query.
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    # --------------------------------------------------
    # LEFT COLUMN: SEARCH RESULTS
    # --------------------------------------------------

    with left_column:

        st.subheader("Search Results")

        if not documents:
            st.info("No matching emails found.")

        for index, (document, metadata) in enumerate(
            zip(documents, metadatas)
        ):

            with st.container(border=True):

                st.markdown(
                    f"**{metadata.get('sender', 'Unknown sender')}**"
                )

                st.caption(metadata.get("subject", "No Subject"))

                st.write(
                    metadata.get("summary", document[:200])
                )

                # Select a search result for the right panel
                if st.button(
                    "Open",
                    key=f"open_search_{index}",
                    use_container_width=True,
                ):
                    st.session_state["selected_search_index"] = index

    # --------------------------------------------------
    # RIGHT COLUMN: SELECTED SEARCH RESULT
    # --------------------------------------------------

    with right_column:

        st.subheader("Message")

        selected_index = st.session_state.get(
            "selected_search_index", 0
        )

        if documents and selected_index < len(documents):

            metadata = metadatas[selected_index]

            st.markdown(
                f"**From:** {metadata.get('sender', '')}"
            )

            st.markdown(
                f"**Subject:** {metadata.get('subject', '')}"
            )

            st.divider()

            # Display the retrieved email document
            st.write(documents[selected_index])

            st.divider()

            # Display analysis metadata stored in ChromaDB
            st.subheader("AI Email Analysis")

            st.markdown("**Summary**")
            st.write(metadata.get("summary", "Not available"))

            col1, col2 = st.columns(2)

            with col1:

                st.markdown("**Urgency**")
                st.write(metadata.get("urgency", "Not available"))

                st.markdown("**Intent**")
                st.write(metadata.get("intent", "Not available"))

                st.markdown("**Topic**")
                st.write(metadata.get("topic", "Not available"))

            with col2:

                st.markdown("**Sentiment**")
                st.write(metadata.get("sentiment", "Not available"))

                st.markdown("**Profanity Detection**")
                st.write(metadata.get("profanity", "Not available"))

                st.markdown("**Unsafe Content Detection**")
                st.write(
                    metadata.get("unsafe_content", "Not available")
                )

        else:
            st.info("Select a search result.")

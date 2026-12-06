# AI-Powered Email Assistant

An AI-powered Gmail assistant that helps users understand, search, and
respond to emails. The application combines a Streamlit interface, a
FastAPI backend, large language models, text embeddings, ChromaDB, and a
Retrieval-Augmented Generation (RAG) pipeline.

## Features

-   **Gmail integration:** Fetch recent emails from a Gmail account
    using the Gmail API and OAuth 2.0.
-   **Email content extraction:** Read sender, subject, date, labels,
    thread ID, plain-text body, and original HTML body.
-   **HTML email preview:** Display the original HTML email in the
    Streamlit interface. If HTML is unavailable, display the readable
    text body.
-   **AI email analysis:** Generate an email summary and identify
    urgency, intent, topic, sentiment, profanity, and potentially unsafe
    content.
-   **Persistent email storage:** Store email embeddings and associated
    metadata in a local ChromaDB collection.
-   **Semantic search:** Search stored emails by meaning rather than
    relying only on exact keyword matches.
-   **RAG-based reply generation:** Retrieve relevant historical emails
    and use them as context when generating a reply to the selected
    email.
-   **Streaming replies:** Stream generated reply text from FastAPI to
    Streamlit as it is produced.
-   **Editable replies:** Review and edit the generated response before
    sending it.
-   **Gmail reply sending:** Send the reply through Gmail in the
    original email thread.

## Architecture

The project uses a simple frontend--backend architecture. Streamlit
handles the user interface, while FastAPI exposes the application
endpoints and coordinates the supporting modules.

``` text
                     USER
                       |
                       v
              STREAMLIT FRONTEND
                    app.py
                       |
                HTTP requests
                       |
                       v
                FASTAPI BACKEND
                   main.py
                       |
       +---------------+----------------+
       |               |                |
       v               v                v
  gmail_client.py  email_analyzer.py  vector_store.py
       |               |                |
       v               v          +-----+------+
   Gmail API        Groq LLM       |            |
                                  v            v
                           Sentence        ChromaDB
                           Transformers    (chroma_db)
                                  |
                                  v
                           Email embeddings

                       RAG workflow
                         rag.py
                           |
               +-----------+-----------+
               |                       |
               v                       v
          vector_store.py           Groq LLM
          (retrieve emails)      (generate reply)
               |
               v
       Relevant email context
               |
               v
       Streamed response to
        Streamlit frontend
```

### Main request flows

**1. Fetch and analyze emails**

1.  The user clicks **Fetch Recent Emails** in Streamlit.
2.  `app.py` sends a request to the FastAPI `/emails` endpoint.
3.  `main.py` calls `gmail_client.py` to retrieve recent messages from
    Gmail.
4.  `gmail_client.py` parses the message headers and MIME body parts. It
    preserves the HTML body for display and creates a readable text body
    for AI processing.
5.  `email_analyzer.py` sends the email content to the Groq LLM for
    structured analysis.
6.  `vector_store.py` converts the email text into an embedding using
    Sentence Transformers and stores the embedding, document, and
    analysis metadata in ChromaDB.
7.  The backend returns the emails and their analysis to Streamlit.

Previously stored emails are reused rather than inserted again. The
**Analyze Email** button displays the analysis already returned with the
selected email; it does not trigger a second LLM analysis request.

**2. Semantic email search**

1.  The user enters a natural-language query in the Streamlit sidebar.
2.  `app.py` sends the query to `/search-emails`.
3.  `vector_store.py` converts the query into an embedding using the
    same Sentence Transformer model used for email indexing.
4.  ChromaDB compares the query embedding with stored email embeddings
    and returns the most similar records.
5.  Streamlit displays the matching emails and their stored analysis
    metadata.

**3. RAG reply generation**

1.  The user selects an email and clicks **Generate Reply**.
2.  Streamlit requests `/generate-reply/{email_id}`.
3.  `main.py` retrieves the original email through `gmail_client.py` and
    passes it to `rag.py`.
4.  `rag.py` embeds the current email's body and calls `vector_store.py`
    to retrieve up to two similar historical emails.
5.  Retrieved results are filtered using a distance threshold, and the
    amount of context included in the prompt is limited.
6.  `rag.py` combines the current email and relevant historical context
    using `REPLY_PROMPT` from `prompts.py`.
7.  The Groq LLM generates a reply. The backend streams text chunks to
    Streamlit, where they are displayed as they arrive.
8.  The user can edit the generated text before sending it.

**4. Sending a reply**

1.  The user clicks **Send Reply**.
2.  Streamlit sends the edited reply text to `/send-reply/{email_id}`.
3.  `gmail_client.py` fetches the original Gmail message and prepares a
    reply with the appropriate recipient, subject, `In-Reply-To`,
    `References`, and original thread ID.
4.  The Gmail API sends the message in the original thread.

## Technology Stack

  -----------------------------------------------------------------------
  Technology                          Purpose
  ----------------------------------- -----------------------------------
  Python                              Main programming language

  Streamlit                           Frontend and interactive user
                                      interface

  FastAPI                             Backend REST API

  Gmail API                           Fetching emails and sending replies

  Google OAuth 2.0                    Gmail authorization

  Groq API                            LLM-based email analysis and reply
                                      generation

  Sentence Transformers               Converting email text and queries
                                      into embeddings

  ChromaDB                            Persistent vector storage and
                                      similarity search

  Requests                            HTTP communication between
                                      Streamlit and FastAPI

  python-dotenv                       Loading environment variables
  -----------------------------------------------------------------------

## Project Structure

``` text
AI-Email-Assistant/
│
├── app.py                 # Streamlit frontend
├── main.py                # FastAPI application and API endpoints
├── gmail_client.py        # Gmail authentication, fetching, parsing, and sending
├── email_analyzer.py      # LLM-based email analysis
├── vector_store.py        # Embedding generation and ChromaDB operations
├── rag.py                 # Retrieval-Augmented reply generation
├── prompts.py             # Prompts for analysis and reply generation
│
├── chroma_db/             # Persistent local ChromaDB data (created at runtime)
├── .env                   # Local environment variables; do not commit
├── .gitignore
└── requirements.txt       # Python dependencies
```

## Getting Started

### 1. Prerequisites

-   Python 3.10 or a compatible newer version
-   A Gmail account
-   A Google Cloud project with the Gmail API enabled
-   Google OAuth client credentials
-   A Groq API key

### 2. Clone the repository

``` bash
git clone <YOUR_REPOSITORY_URL>
cd <YOUR_PROJECT_DIRECTORY>
```

### 3. Create and activate a virtual environment

**Windows --- Command Prompt / PowerShell**

``` bash
python -m venv .venv
.venv\Scripts\activate
```

**Windows --- Git Bash**

``` bash
python -m venv .venv
source .venv/Scripts/activate
```

**macOS / Linux**

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install dependencies

``` bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root. Add the values for your own
accounts and API credentials:

``` env
GROQ_API_KEY=your_groq_api_key
LLM_MODEL_NAME=your_groq_model_name
EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2

GOOGLE_CLIENT_ID=your_google_oauth_client_id
GOOGLE_CLIENT_SECRET=your_google_oauth_client_secret
GOOGLE_REFRESH_TOKEN=your_google_refresh_token
GOOGLE_OAUTH_SCOPES=https://www.googleapis.com/auth/gmail.readonly,https://www.googleapis.com/auth/gmail.send
TOKEN_URI=https://oauth2.googleapis.com/token
```

Do not add real credentials to this README or commit your `.env` file.

### 6. Configure Gmail OAuth

1.  Open the [Google Cloud Console](https://console.cloud.google.com/).
2.  Create or select a project.
3.  Enable the **Gmail API** for that project.
4.  Configure the OAuth consent screen as required for your account and
    testing setup.
5.  Create an OAuth 2.0 client ID and client secret.
6.  Add the authorized Gmail API scopes used by this project:
    -   `https://www.googleapis.com/auth/gmail.readonly`
    -   `https://www.googleapis.com/auth/gmail.send`
7.  Obtain a refresh token for the same OAuth client and scopes.
8.  Add the client ID, client secret, refresh token, and scopes to your
    local `.env` file.

The application uses the refresh token to obtain fresh access tokens
when it communicates with Gmail. Keep the refresh token private. Never
commit it to Git.

You can use Google's [OAuth 2.0
Playground](https://developers.google.com/oauthplayground/) to obtain
tokens when configured with your own OAuth client credentials.

### 7. Run the application

The frontend and backend run as separate processes. Open two terminals
in the project directory and activate the virtual environment in both.

**Terminal 1 --- Start FastAPI**

``` bash
uvicorn main:app --reload
```

The backend runs at:

``` text
http://127.0.0.1:8000
```

FastAPI's interactive API documentation is available at:

``` text
http://127.0.0.1:8000/docs
```

**Terminal 2 --- Start Streamlit**

``` bash
streamlit run app.py
```

Streamlit will print the local URL for the frontend, usually:

``` text
http://localhost:8501
```

Use the Streamlit interface to fetch emails, search, analyze, generate
replies, edit them, and send replies.

## API Endpoints

  -----------------------------------------------------------------------------------------
  Method                  Endpoint                                  Purpose
  ----------------------- ----------------------------------------- -----------------------
  `GET`                   `/`                                       Check that the API is
                                                                    running

  `GET`                   `/health`                                 Health check

  `GET`                   `/emails?limit=10`                        Fetch recent emails,
                                                                    analyze new ones, and
                                                                    store them

  `GET`                   `/search-emails?query=...&top_k=5`        Search stored emails
                                                                    semantically

  `GET`                   `/generate-reply/{email_id}`              Generate and stream a
                                                                    RAG-based reply

  `POST`                  `/send-reply/{email_id}?reply_text=...`   Send a reply in the
                                                                    original Gmail thread
  -----------------------------------------------------------------------------------------

The reply-generation endpoint streams plain text chunks using FastAPI's
`StreamingResponse`.

## Understanding the RAG Pipeline

This project implements a basic RAG workflow directly in Python rather
than relying on a RAG framework.

1.  **Embedding:** The current email body is converted into a numerical
    vector using Sentence Transformers.
2.  **Retrieval:** ChromaDB searches for semantically similar historical
    emails.
3.  **Filtering and context preparation:** The implementation keeps a
    small number of relevant results and limits their text length to
    control prompt size.
4.  **Augmentation:** The original email and retrieved historical
    context are inserted into the reply prompt.
5.  **Generation:** The Groq LLM uses the augmented prompt to generate a
    reply.
6.  **Streaming:** The generated response is yielded in chunks and
    displayed by the frontend.

The same embedding model is used for stored emails and search queries so
that their vectors can be compared in the same vector space.

## Data Storage and Privacy

-   ChromaDB uses a local persistent directory named `chroma_db`.
-   Email content and analysis metadata are stored locally in the vector
    database.
-   Gmail access is performed using the configured OAuth credentials.
-   API keys, OAuth client secrets, and refresh tokens must remain in
    the local `.env` file.
-   Do not commit `.env`, OAuth token files, virtual environments, or
    local database contents to a public repository.

Review `.gitignore` before committing to make sure sensitive files and
local runtime data are excluded.

## Current Scope and Limitations

-   The project is a learning-focused application, not a
    production-grade multi-user email platform.
-   Gmail is the supported email provider.
-   The local ChromaDB collection is intended for the configured project
    environment.
-   The RAG implementation retrieves a small number of similar
    historical emails and uses simple distance filtering and text-length
    limits.
-   Reply quality depends on the relevance and quality of the retrieved
    emails and the LLM output. Review generated replies before sending.
-   The application currently uses a straightforward email-processing
    and retrieval flow rather than a multi-agent architecture.

## Future Improvements

Possible extensions include retrieval evaluation, improved filtering and
ranking, stronger email safety checks, support for additional email
providers, user authentication, and more comprehensive automated tests.

## Security Reminder

Never publish API keys, OAuth client secrets, refresh tokens, personal
email data, or the local ChromaDB database. If a credential is
accidentally exposed, revoke or rotate it immediately.

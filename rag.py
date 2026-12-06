
import os

from dotenv import load_dotenv
from groq import Groq

from prompts import REPLY_PROMPT
from vector_store import search_emails


load_dotenv()


client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

LLM_MODEL = os.getenv("LLM_MODEL_NAME")


def generate_reply_stream(email):

    # Retrieve the two most similar historical emails
    results = search_emails(
        email["body"],
        top_k=2,
    )

    documents = results.get("documents", [[]])[0]
    distances = results.get("distances", [[]])[0]

    # Keep only relevant emails and limit their size
    relevant_emails = [
        document[:2500]
        for document, distance in zip(documents, distances)
        if distance < 1.5
    ]

    # Combine retrieved emails into RAG context
    context = (
        "\n\n---\n\n".join(relevant_emails)
        if relevant_emails
        else "No relevant historical context found."
    )

    # Limit the original email body to control prompt size
    email_text = f"""
From: {email["sender"]}
Subject: {email["subject"]}

{email["body"][:6000]}
"""

    # Insert the original email and retrieved context into the prompt
    prompt = REPLY_PROMPT.format(
        email=email_text,
        context=context,
    )

    # Generate the reply using Groq's streaming API
    stream = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        temperature=0.3,
        max_completion_tokens=1000,
        stream=True,
    )

    # Yield generated text chunks as they arrive
    for chunk in stream:
        content = chunk.choices[0].delta.content

        if content:
            yield content

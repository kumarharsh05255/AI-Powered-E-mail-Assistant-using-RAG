
import os
import json

from dotenv import load_dotenv
from groq import Groq

from prompts import SYSTEM_PROMPT, ANALYSIS_PROMPT


load_dotenv()


client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

LLM_MODEL = os.getenv("LLM_MODEL_NAME")


def format_email(email):
    return f"""
From: {email["sender"]}
Subject: {email["subject"]}

{email["body"]}
"""


def analyze_email(email):
    email_text = format_email(email)

    prompt = ANALYSIS_PROMPT.format(
        email=email_text
    )

    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0,
    )

    return json.loads(
        response.choices[0].message.content
    )

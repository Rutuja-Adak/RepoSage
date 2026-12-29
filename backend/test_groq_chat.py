import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

try:
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": "You are a helpful programming assistant."
            },
            {
                "role": "user",
                "content": "Explain what a Python function is in two sentences."
            }
        ],
        temperature=0.1,
        max_completion_tokens=300
    )

    print("\nGROQ RESPONSE:")
    print(response.choices[0].message.content)
    print("\nFINISH REASON:")
    print(response.choices[0].finish_reason)

except Exception as error:
    print("\nGROQ ERROR:")
    print(error)
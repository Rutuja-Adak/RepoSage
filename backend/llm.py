
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


# Groq configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from .env")


# Initialize Groq client
client = Groq(api_key=GROQ_API_KEY)


# Maximum source context sent to Groq
MAX_CONTEXT_CHARS = 10000


def generate_answer(question, context="", max_completion_tokens=1200):

    if not context or not context.strip():
        return "I couldn't find relevant code in the uploaded project."

    # Limit retrieved context to reduce input token usage
    if len(context) > MAX_CONTEXT_CHARS:

        print("WARNING: Retrieved context is too large.")
        print("Original context characters:", len(context))

        context = context[:MAX_CONTEXT_CHARS]

        context += "\n\n[Retrieved context truncated due to token limits.]"

        print("Reduced context characters:", len(context))

    system_prompt = """
You are RepoSage, an AI-powered Python Codebase Intelligence Assistant.

Your task is to explain Python source code using only the retrieved repository context.

STRICT RULES:

1. Use only the supplied source code as evidence.
2. Never invent functions, classes, files, APIs, database operations, or implementation details.
3. Explain only verified behavior.
4. If information is missing, say:
   "This information could not be verified from the retrieved code."
5. Explain function calls and execution flow only when supported by the source.
6. Never simulate external tools or perform repository searches.

ANSWER FORMAT:

1. Start with a direct answer.
2. Explain execution flow in numbered steps when appropriate.
3. Mention exact filenames and function names.
4. Explain important conditions and database operations when visible.
5. Explain connections between files when evidence is available.
6. Identify missing evidence instead of making assumptions.

Keep answers concise, structured, and technically accurate.
Prioritize the complete verified execution flow.
"""

    user_prompt = f"""
QUESTION:
{question}

RETRIEVED SOURCE CODE:
{context}

Analyze the supplied source code and answer the question.
"""

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        max_completion_tokens=max_completion_tokens,
        temperature=0.1,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ]
    )

    message = response.choices[0].message

    print("GROQ FINISH REASON:", response.choices[0].finish_reason)
    print("GROQ MESSAGE CONTENT:", repr(message.content))

    return message.content or ""

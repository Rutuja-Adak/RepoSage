
import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    print("GROQ_API_KEY is missing.")
    raise SystemExit(1)

client = Groq(api_key=api_key)

try:
    models = client.models.list()

    print("\nMODELS AVAILABLE TO YOUR API KEY:\n")

    for model in models.data:
        if getattr(model, "active", True):
            print(model.id)

except Exception as error:
    print("MODEL LIST ERROR:", error)

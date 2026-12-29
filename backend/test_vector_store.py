from pathlib import Path

from code_parser import parse_project
from embedding import generate_embeddings
from vector_store import store_code_chunks


# Find Python files
python_files = list(Path("extracted").rglob("*.py"))

# Parse project
chunks = parse_project(python_files)

print("Total code chunks:", len(chunks))

# Generate embeddings
code_texts = [chunk["code"] for chunk in chunks]

embeddings = generate_embeddings(code_texts)

print("Total embeddings:", len(embeddings))

# Store in Supabase
store_code_chunks(chunks, embeddings)
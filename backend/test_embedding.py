from pathlib import Path
from code_parser import parse_project
from embedding import generate_embeddings

# Find extracted Python files
python_files = list(Path("extracted").rglob("*.py"))

# Parse Python files into code chunks
chunks = parse_project(python_files)

print("Total code chunks:", len(chunks))

# Extract code text
code_texts = [chunk["code"] for chunk in chunks]

# Generate embeddings
vectors = generate_embeddings(code_texts)

print("\nTotal embeddings generated:", len(vectors))
print("Embedding dimension:", len(vectors[0]))

print("\nFirst embedding generated successfully!")
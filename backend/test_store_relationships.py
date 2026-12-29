
from pathlib import Path

from ingestion import extract_project
from code_parser import parse_project
from vector_store import store_function_relationships

ZIP_PATH = Path("uploads/project.zip")

# Extract project
python_files = extract_project(ZIP_PATH)

# Parse functions and relationships
chunks, relationships = parse_project(python_files)

print("Parsed relationships:", len(relationships))

# Store updated relationships
stored = store_function_relationships(relationships)

print("Stored relationships:", len(stored))
print("Relationship update completed!")

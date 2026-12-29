
from pathlib import Path
from ingestion import extract_project
from code_parser import parse_project

ZIP_PATH = Path("uploads/project.zip")

# Extract Python files
python_files = extract_project(ZIP_PATH)

# Parse chunks and relationships
chunks, relationships = parse_project(python_files)

print("\nTotal Python files:", len(python_files))
print("Total code chunks:", len(chunks))
print("Total function relationships:", len(relationships))

print("\n========== CODE CHUNKS ==========")

for chunk in chunks[:10]:
    print("\nType:", chunk["type"])
    print("Name:", chunk["name"])
    print("File:", chunk["file"])
    print("Lines:", chunk["start_line"], "-", chunk["end_line"])

print("\n========== FUNCTION RELATIONSHIPS ==========")

for relationship in relationships[:20]:
    print(
        relationship["caller"],
        "--calls-->",
        relationship["callee"],
        "| File:",
        relationship["file"],
        "| Line:",
        relationship["line"]
    )

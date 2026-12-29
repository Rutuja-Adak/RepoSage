from retrieval import search_code

question = "How does user authentication work in this project?"

results = search_code(question)

print("\nSearch results:", len(results))

for result in results:

    print("\nFunction/Class:", result["name"])
    print("File:", result["file_path"])
    print("Lines:", result["start_line"], "-", result["end_line"])
    print("Similarity:", round(result["similarity"], 4))
    print("Code:")
    print(result["code"])
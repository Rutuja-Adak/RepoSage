
from supabase_client import supabase


def store_code_chunks(chunks, embeddings, repository_id):

    records = []

    for chunk, embedding in zip(chunks, embeddings):

        records.append({
            # Repository tracking
            "repository_id": repository_id,

            # Existing code chunk fields
            "chunk_type": chunk["type"],
            "name": chunk["name"],
            "qualified_name": chunk.get("qualified_name"),
            "file_path": chunk["file"],
            "start_line": chunk["start_line"],
            "end_line": chunk["end_line"],
            "code": chunk["code"],
            "embedding": embedding
        })

    if records:
        response = supabase.table(
            "code_chunks"
        ).insert(records).execute()

        print(
            f"Successfully stored {len(response.data)} code chunks!"
        )

        return response.data

    return []


def store_function_relationships(relationships, repository_id):

    records = []

    for relationship in relationships:

        records.append({
            # Repository tracking
            "repository_id": repository_id,

            # Existing relationship fields
            "caller": relationship["caller"],
            "callee": relationship["callee"],
            "source_file": relationship["file"],
            "target_file": relationship["target_file"],
            "line_number": relationship["line"],
            "target_start_line": relationship["target_start_line"],

            # Qualified-name AST fields
            "caller_qualified_name": relationship.get(
                "caller_qualified_name"
            ),
            "call_expression": relationship.get(
                "call_expression"
            ),
            "target_qualified_name": relationship.get(
                "target_qualified_name"
            )
        })

    if records:
        response = supabase.table(
            "function_relationships"
        ).insert(records).execute()

        print(
            f"Successfully stored {len(response.data)} function relationships!"
        )

        return response.data

    return []

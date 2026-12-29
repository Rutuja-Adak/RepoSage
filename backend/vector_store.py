
from supabase_client import supabase
from embedding import generate_embeddings


BATCH_SIZE = 10


def store_code_chunks(chunks, embeddings, repository_id):
    """Generate and store code embeddings in small batches."""

    total_stored = 0

    if embeddings is not None and len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count do not match.")

    for start in range(0, len(chunks), BATCH_SIZE):

        batch_chunks = chunks[start:start + BATCH_SIZE]

        # Generate embeddings only for the current batch
        if embeddings is None:
            texts = [
                f"{chunk['type']} {chunk['name']}\n{chunk['code']}"
                for chunk in batch_chunks
            ]

            batch_embeddings = generate_embeddings(texts)
        else:
            batch_embeddings = embeddings[start:start + BATCH_SIZE]

        records = []

        for chunk, embedding in zip(batch_chunks, batch_embeddings):

            records.append({
                "repository_id": repository_id,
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
            supabase.table("code_chunks").insert(
                records,
                returning="minimal"
            ).execute()

            total_stored += len(records)

        del records
        del batch_chunks

        if embeddings is None:
            del texts
            del batch_embeddings

    print(f"Successfully stored {total_stored} code chunks!")

    return total_stored


def store_function_relationships(relationships, repository_id):
    """Store function relationships in small batches."""

    total_stored = 0

    for start in range(0, len(relationships), BATCH_SIZE):

        batch = relationships[start:start + BATCH_SIZE]

        records = []

        for relationship in batch:

            records.append({
                "repository_id": repository_id,
                "caller": relationship["caller"],
                "callee": relationship["callee"],
                "source_file": relationship["file"],
                "target_file": relationship["target_file"],
                "line_number": relationship["line"],
                "target_start_line": relationship["target_start_line"],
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
            supabase.table("function_relationships").insert(
                records,
                returning="minimal"
            ).execute()

            total_stored += len(records)

        del records
        del batch

    print(f"Successfully stored {total_stored} function relationships!")

    return total_stored

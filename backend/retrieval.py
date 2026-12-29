
from embedding import generate_embedding
from supabase_client import supabase


def normalize_path(path):
    """Normalize repository paths for consistent comparison."""
    path = path.replace("\\", "/")

    if path.startswith("extracted/"):
        path = path[len("extracted/"):]

    return path


def search_code(question, repository_id, match_count=10):

    query_embedding = generate_embedding(question)

    response = supabase.rpc(
        "match_code_chunks",
        {
            "query_embedding": query_embedding,
            "filter_repository_id": repository_id,
            "match_count": match_count
        }
    ).execute()

    results = response.data or []

    unique_results = []
    seen_chunks = set()

    for result in results:
        chunk_key = (
            normalize_path(result["file_path"]),
            result["name"],
            result["start_line"],
            result["end_line"]
        )

        if chunk_key not in seen_chunks:
            seen_chunks.add(chunk_key)
            result["retrieval_type"] = "semantic"
            unique_results.append(result)

    return unique_results


def search_related_code(
    initial_results,
    repository_id,
    max_depth=2,
    max_related=15,
    exclude_guest=False
):
    """Find connected functions within the selected repository."""

    if not initial_results:
        return []

    response = (
        supabase
        .table("function_relationships")
        .select("*")
        .eq("repository_id", repository_id)
        .execute()
    )

    relationships = response.data or []

    queue = []

    for result in initial_results:

        name = result["name"]
        file_path = normalize_path(result["file_path"])

        if exclude_guest and (
            "guest" in name.lower()
            or "guest" in file_path.lower()
        ):
            continue

        queue.append((name, file_path, 0))

    normalized_relationships = []

    for relationship in relationships:

        caller_key = (
            relationship["caller"],
            normalize_path(relationship["source_file"])
        )

        callee_key = (
            relationship["callee"],
            normalize_path(relationship["target_file"])
        )

        normalized_relationships.append(
            (caller_key, callee_key)
        )

    visited = set()
    related_results = []
    added_chunks = set()

    while queue and len(related_results) < max_related:

        current_name, current_file, depth = queue.pop(0)

        current_key = (
            current_name,
            normalize_path(current_file)
        )

        if current_key in visited:
            continue

        visited.add(current_key)

        if depth >= max_depth:
            continue

        for caller_key, callee_key in normalized_relationships:

            neighbor = None

            if caller_key == current_key:
                neighbor = callee_key

            elif callee_key == current_key:
                neighbor = caller_key

            if not neighbor:
                continue

            function_name, file_path = neighbor

            if exclude_guest and (
                "guest" in function_name.lower()
                or "guest" in file_path.lower()
            ):
                continue

            if neighbor in visited:
                continue

            queue.append((
                function_name,
                file_path,
                depth + 1
            ))

            code_response = (
                supabase
                .table("code_chunks")
                .select("*")
                .eq("repository_id", repository_id)
                .eq("name", function_name)
                .execute()
            )

            for item in code_response.data or []:

                item_file = normalize_path(item["file_path"])

                if item_file != file_path:
                    continue

                chunk_key = (
                    item_file,
                    item["name"],
                    item["start_line"],
                    item["end_line"]
                )

                if chunk_key in added_chunks:
                    continue

                added_chunks.add(chunk_key)

                item["retrieval_type"] = "related"
                item["relationship_depth"] = depth + 1

                related_results.append(item)

                if len(related_results) >= max_related:
                    break

            if len(related_results) >= max_related:
                break

    return related_results

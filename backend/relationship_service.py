
from supabase_client import supabase


def get_all_relationships(repository_id):

    response = (
        supabase
        .table("function_relationships")
        .select("*")
        .eq("repository_id", repository_id)
        .execute()
    )

    return response.data or []


def get_function_dependencies(function_name, repository_id):

    query = (
        supabase
        .table("function_relationships")
        .select("*")
        .eq("repository_id", repository_id)
    )

    if "." in function_name:
        response = query.eq(
            "caller_qualified_name", function_name
        ).execute()
    else:
        response = query.eq(
            "caller", function_name
        ).execute()

    return response.data or []


def get_function_callers(function_name, repository_id):

    query = (
        supabase
        .table("function_relationships")
        .select("*")
        .eq("repository_id", repository_id)
    )

    if "." in function_name:
        response = query.eq(
            "target_qualified_name", function_name
        ).execute()
    else:
        response = query.eq(
            "callee", function_name
        ).execute()

    return response.data or []


def get_function_impact(function_name, repository_id):

    relationships = get_all_relationships(repository_id)

    callers_map = {}

    for item in relationships:

        callee = item.get("callee")
        target_qualified_name = (
            item.get("target_qualified_name") or callee
        )

        if callee:
            callers_map.setdefault(callee, []).append(item)

        if target_qualified_name and target_qualified_name != callee:
            callers_map.setdefault(
                target_qualified_name, []
            ).append(item)

    visited = {function_name}
    queue = [(function_name, 0)]

    impacted_functions = []
    impact_keys = set()

    while queue:

        current_function, depth = queue.pop(0)

        callers = callers_map.get(current_function, [])

        for item in callers:

            caller = item.get("caller")
            caller_qualified_name = (
                item.get("caller_qualified_name") or caller
            )

            source_file = item.get("source_file")
            caller_identity = caller_qualified_name

            function_key = (caller_identity, source_file)

            if function_key in visited:
                continue

            visited.add(function_key)

            impact_depth = depth + 1

            relationship_key = (
                caller_identity,
                source_file,
                item.get("line_number")
            )

            if relationship_key not in impact_keys:

                impact_keys.add(relationship_key)

                impacted_functions.append({
                    "function": caller_identity,
                    "file": source_file,
                    "line": item.get("line_number"),
                    "depth": impact_depth,
                    "parent_function": current_function,
                    "impact_type": (
                        "Direct"
                        if impact_depth == 1
                        else "Indirect"
                    )
                })

            queue.append((caller_identity, impact_depth))

    return {
        "function": function_name,
        "total_impacted_functions": len(impacted_functions),
        "impacted_functions": impacted_functions
    }

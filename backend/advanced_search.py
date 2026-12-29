
import ast
import re
from pathlib import PurePosixPath

from code_explorer import (
    get_repository_files,
    get_repository_id,
    list_storage_files
)
from repository_storage import download_repository_file
from module_analyzer import analyze_python_modules
from retrieval import search_code


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def get_call_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        return node.attr

    return None


def get_string_argument(call_node, argument_name=None, position=0):

    if argument_name:
        for keyword in call_node.keywords:
            if keyword.arg == argument_name:
                if isinstance(keyword.value, ast.Constant):
                    return keyword.value.value

    if len(call_node.args) > position:
        value = call_node.args[position]

        if isinstance(value, ast.Constant):
            return value.value

    return None


def join_routes(prefix, route):

    prefix = prefix or ""
    route = route or ""

    combined = f"{prefix.rstrip('/')}/{route.lstrip('/')}"

    if not combined.startswith("/"):
        combined = "/" + combined

    if combined != "/":
        combined = combined.rstrip("/")

    return combined


def normalize_endpoint(query):

    query = query.strip()

    if not query.startswith("/"):
        return None

    query = re.sub(r"/+", "/", query)

    if len(query) > 1:
        query = query.rstrip("/")

    return query.lower()


# ==========================================
# REPOSITORY FILE RETRIEVAL
# ==========================================

def get_repository_source_files(repository_name):

    repository_id = get_repository_id(repository_name)

    stored_files = list_storage_files(repository_id)

    source_files = {}

    for relative_path in sorted(stored_files):

        if not relative_path.lower().endswith(".py"):
            continue

        try:
            storage_path = f"{repository_id}/{relative_path}"

            content = download_repository_file(storage_path)

            source_files[
                f"{repository_name}/{relative_path}"
            ] = content.decode(
                "utf-8",
                errors="replace"
            )

        except Exception as error:
            print(
                f"Unable to read {relative_path}: {error}"
            )

    if not source_files:
        raise FileNotFoundError("Repository not found or contains no readable Python files.")

    return source_files


# ==========================================
# ENDPOINT DISCOVERY
# ==========================================

def discover_repository_endpoints(repository_name):

    source_files = get_repository_source_files(repository_name)

    endpoints = []

    for file_path, source_code in sorted(source_files.items()):

        try:
            tree = ast.parse(source_code)

        except SyntaxError:
            continue

        lines = source_code.splitlines()
        router_prefixes = {}

        for node in ast.walk(tree):

            if isinstance(node, (ast.Assign, ast.AnnAssign)):

                value = node.value

                if not isinstance(value, ast.Call):
                    continue

                if get_call_name(value.func) != "APIRouter":
                    continue

                prefix = get_string_argument(
                    value,
                    argument_name="prefix"
                )

                if isinstance(node, ast.Assign):

                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            router_prefixes[target.id] = prefix or ""

                elif isinstance(node.target, ast.Name):
                    router_prefixes[node.target.id] = prefix or ""

        for node in ast.walk(tree):

            if not isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                continue

            for decorator in node.decorator_list:

                if not isinstance(decorator, ast.Call):
                    continue

                if not isinstance(decorator.func, ast.Attribute):
                    continue

                method = decorator.func.attr.lower()

                supported_methods = {
                    "get", "post", "put", "patch",
                    "delete", "options", "head"
                }

                if method not in supported_methods:
                    continue

                receiver = decorator.func.value

                if not isinstance(receiver, ast.Name):
                    continue

                route = get_string_argument(decorator)

                if route is None:
                    route = get_string_argument(
                        decorator,
                        argument_name="path"
                    )

                if not isinstance(route, str):
                    continue

                prefix = router_prefixes.get(
                    receiver.id,
                    ""
                )

                endpoint_path = join_routes(prefix, route)

                start_line = node.lineno
                end_line = node.end_lineno

                code = "\n".join(
                    lines[start_line - 1:end_line]
                )

                endpoints.append({
                    "type": "endpoint",
                    "name": node.name,
                    "method": method.upper(),
                    "endpoint": endpoint_path,
                    "file_path": file_path,
                    "start_line": start_line,
                    "end_line": end_line,
                    "code": code,
                    "description": (
                        f"FastAPI {method.upper()} endpoint "
                        f"handled by {node.name}"
                    )
                })

    return endpoints


# ==========================================
# RESOLVE ENDPOINT
# ==========================================

def resolve_endpoint_query(query, repository_name):

    endpoint_path = normalize_endpoint(query)

    if not endpoint_path:
        return []

    endpoints = discover_repository_endpoints(repository_name)

    return [
        {
            **endpoint,
            "retrieval_type": "exact_endpoint"
        }
        for endpoint in endpoints
        if normalize_endpoint(endpoint["endpoint"]) == endpoint_path
    ]


# ==========================================
# MAIN SEARCH
# ==========================================

def search_repository(
    query,
    repository_name,
    repository_id,
    search_type="all",
    limit=50
):

    query = query.strip()

    if not query:
        return {
            "query": query,
            "search_type": search_type,
            "total_results": 0,
            "results": []
        }

    query_lower = query.lower()
    results = []

    # 1. Python file search
    if search_type in ["all", "files"]:

        files = get_repository_files(repository_name)

        for file in files:

            if query_lower in file["file_name"].lower():

                results.append({
                    "type": "file",
                    "name": file["file_name"],
                    "file_path": file["file_path"],
                    "description": "Python source file"
                })

    # 2. Functions and classes
    if search_type in ["all", "functions", "classes"]:

        modules = analyze_python_modules(repository_name)

        for module in modules:

            if search_type in ["all", "functions"]:

                for function in module["functions"]:

                    if query_lower in function.lower():

                        results.append({
                            "type": "function",
                            "name": function,
                            "file_path": module["file_path"],
                            "description": "Python function"
                        })

            if search_type in ["all", "classes"]:

                for class_name in module["classes"]:

                    if query_lower in class_name.lower():

                        results.append({
                            "type": "class",
                            "name": class_name,
                            "file_path": module["file_path"],
                            "description": "Python class"
                        })

    # 3. Keyword search
    if search_type in ["all", "keywords"]:

        source_files = get_repository_source_files(repository_name)

        for file_path, source_code in source_files.items():

            lines = source_code.splitlines()

            for line_number, line in enumerate(lines, start=1):

                if query_lower in line.lower():

                    results.append({
                        "type": "keyword",
                        "name": line.strip()[:150],
                        "file_path": file_path,
                        "line": line_number,
                        "description": "Source code match"
                    })

    # 4. Endpoint search
    if search_type in ["all", "endpoints"]:

        results.extend(
            resolve_endpoint_query(
                query,
                repository_name
            )
        )

    # 5. Semantic search
    if search_type == "semantic":

        semantic_results = search_code(
            query,
            repository_id=repository_id,
            match_count=limit
        )

        for item in semantic_results:

            results.append({
                "type": "semantic",
                "name": item["name"],
                "file_path": item["file_path"],
                "start_line": item["start_line"],
                "end_line": item["end_line"],
                "similarity": item.get("similarity"),
                "code": item["code"],
                "description": "Semantically relevant code"
            })

    # Remove duplicates
    unique_results = []
    seen_results = set()

    for result in results:

        result_key = (
            result.get("type"),
            result.get("name"),
            result.get("file_path"),
            result.get("start_line"),
            result.get("endpoint")
        )

        if result_key not in seen_results:
            seen_results.add(result_key)
            unique_results.append(result)

    unique_results = unique_results[:limit]

    return {
        "query": query,
        "search_type": search_type,
        "total_results": len(unique_results),
        "results": unique_results
    }

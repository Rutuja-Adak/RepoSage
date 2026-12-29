
from pathlib import Path
import ast
import re

from code_explorer import get_repository_files
from module_analyzer import analyze_python_modules
from retrieval import search_code


EXTRACTED_DIR = Path("extracted")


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
# REPOSITORY PATH
# ==========================================

def get_repository_path(repository_name):

    repository_path = (EXTRACTED_DIR / repository_name).resolve()
    extracted_root = EXTRACTED_DIR.resolve()

    if not repository_path.is_relative_to(extracted_root):
        raise ValueError("Invalid repository name.")

    if not repository_path.is_dir():
        raise FileNotFoundError("Repository not found.")

    return repository_path


# ==========================================
# ENDPOINT DISCOVERY
# ==========================================

def discover_repository_endpoints(repository_name):

    repository_path = get_repository_path(repository_name)
    extracted_root = EXTRACTED_DIR.resolve()

    endpoints = []

    for file_path in sorted(repository_path.rglob("*.py")):

        try:
            source_code = file_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            tree = ast.parse(source_code)

        except (SyntaxError, OSError):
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

                relative_path = file_path.relative_to(
    extracted_root
).as_posix()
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
                    "file_path": relative_path,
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

        repository_path = get_repository_path(repository_name)
        extracted_root = EXTRACTED_DIR.resolve()

        for file_path in repository_path.rglob("*.py"):

            try:
                lines = file_path.read_text(
                    encoding="utf-8",
                    errors="replace"
                ).splitlines()

                relative_path = file_path.relative_to(
                    extracted_root
                ).as_posix()

                for line_number, line in enumerate(lines, start=1):

                    if query_lower in line.lower():

                        results.append({
                            "type": "keyword",
                            "name": line.strip()[:150],
                            "file_path": relative_path,
                            "line": line_number,
                            "description": "Source code match"
                        })

            except OSError:
                continue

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

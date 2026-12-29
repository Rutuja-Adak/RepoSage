
import ast
from pathlib import PurePosixPath

from supabase_client import supabase
from repository_storage import download_repository_file


BUCKET_NAME = "repositories"


def get_repository_id(repository_name):
    """Find the repository ID using its name."""

    response = (
        supabase
        .table("repositories")
        .select("id")
        .eq("repo_name", repository_name)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise FileNotFoundError("Repository not found.")

    return response.data[0]["id"]


def list_storage_files(repository_id, folder_path=""):
    """Recursively list files stored for a repository."""

    response = (
        supabase.storage
        .from_(BUCKET_NAME)
        .list(
            f"{repository_id}/{folder_path}".rstrip("/")
        )
    )

    files = []

    for item in response:

        name = item.get("name")

        if not name or name in (".", ".."):
            continue

        relative_path = (
            f"{folder_path}/{name}".strip("/")
        )

        # Supabase Storage folders have no file metadata.
        if item.get("id") is None and item.get("metadata") is None:

            files.extend(
                list_storage_files(
                    repository_id,
                    relative_path
                )
            )

        else:
            files.append(relative_path)

    return files


def get_repository_files(repository_name):
    """Return Python files from the selected repository."""

    repository_id = get_repository_id(repository_name)

    stored_files = list_storage_files(repository_id)

    files = []

    for relative_path in stored_files:

        if not relative_path.lower().endswith(".py"):
            continue

        file_name = PurePosixPath(relative_path).name

        files.append({
            "file_path": f"{repository_name}/{relative_path}",
            "file_name": file_name
        })

    return sorted(
        files,
        key=lambda item: item["file_path"]
    )


def get_file_details(file_path):
    """Return source code and functions/classes with qualified names."""

    file_path = file_path.replace("\\", "/")

    if file_path.startswith("extracted/"):
        file_path = file_path[len("extracted/"):]

    path = PurePosixPath(file_path)

    if (
        path.is_absolute()
        or ".." in path.parts
        or len(path.parts) < 2
    ):
        raise ValueError("Invalid file path.")

    repository_name = path.parts[0]
    relative_path = PurePosixPath(*path.parts[1:]).as_posix()

    if not relative_path.lower().endswith(".py"):
        raise FileNotFoundError("Python file not found.")

    repository_id = get_repository_id(repository_name)

    storage_path = f"{repository_id}/{relative_path}"

    try:
        file_content = download_repository_file(storage_path)

        source_code = file_content.decode(
            "utf-8",
            errors="replace"
        )

    except Exception as error:
        print("FILE DOWNLOAD ERROR:", error)
        raise FileNotFoundError("Python file not found.")

    try:
        tree = ast.parse(source_code)

    except SyntaxError:
        tree = None

    functions = []
    classes = []

    if tree:

        class DefinitionVisitor(ast.NodeVisitor):

            def __init__(self):
                self.scope_stack = []

            def visit_ClassDef(self, node):

                qualified_name = ".".join(
                    self.scope_stack + [node.name]
                )

                classes.append({
                    "name": node.name,
                    "qualified_name": qualified_name,
                    "start_line": node.lineno,
                    "end_line": node.end_lineno
                })

                self.scope_stack.append(node.name)
                self.generic_visit(node)
                self.scope_stack.pop()

            def visit_FunctionDef(self, node):
                self.process_function(node)

            def visit_AsyncFunctionDef(self, node):
                self.process_function(node)

            def process_function(self, node):

                qualified_name = ".".join(
                    self.scope_stack + [node.name]
                )

                functions.append({
                    "name": node.name,
                    "qualified_name": qualified_name,
                    "start_line": node.lineno,
                    "end_line": node.end_lineno
                })

                self.scope_stack.append(node.name)

                for statement in node.body:
                    self.visit(statement)

                self.scope_stack.pop()

        visitor = DefinitionVisitor()
        visitor.visit(tree)

    return {
        "file_path": file_path,
        "file_name": path.name,
        "total_lines": len(source_code.splitlines()),
        "source_code": source_code,
        "functions": sorted(
            functions,
            key=lambda item: item["start_line"]
        ),
        "classes": sorted(
            classes,
            key=lambda item: item["start_line"]
        )
    }

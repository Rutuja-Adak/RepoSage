
import ast
from pathlib import PurePosixPath

from code_explorer import get_repository_id, list_storage_files
from repository_storage import download_repository_file


def analyze_python_modules(repository_name):
    """Analyze Python modules within the selected repository."""

    repository_id = get_repository_id(repository_name)

    stored_files = list_storage_files(repository_id)

    modules = []

    for relative_path in sorted(stored_files):

        if not relative_path.lower().endswith(".py"):
            continue

        try:
            storage_path = f"{repository_id}/{relative_path}"

            file_content = download_repository_file(storage_path)

            source_code = file_content.decode(
                "utf-8",
                errors="replace"
            )

            tree = ast.parse(source_code)

            functions = []
            classes = []
            imports = []

            for node in ast.iter_child_nodes(tree):

                if isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    functions.append(node.name)

                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)

                elif isinstance(node, ast.Import):

                    for alias in node.names:
                        imports.append(alias.name)

                elif isinstance(node, ast.ImportFrom):
                    imports.append(node.module or "")

            file_name = PurePosixPath(relative_path).name

            modules.append({
                "file_name": file_name,
                "file_path": f"{repository_name}/{relative_path}",
                "total_lines": len(source_code.splitlines()),
                "functions": functions,
                "classes": classes,
                "imports": imports,
                "total_functions": len(functions),
                "total_classes": len(classes),
                "total_imports": len(imports)
            })

        except (SyntaxError, OSError, ValueError) as error:
            print(f"Unable to analyze {relative_path}: {error}")

    return modules


from pathlib import Path
import ast

EXTRACTED_DIR = Path("extracted")


def analyze_python_modules(repository_name):
    """Analyze Python modules within the selected repository."""

    repository_path = (
        EXTRACTED_DIR / repository_name
    ).resolve()

    extracted_root = EXTRACTED_DIR.resolve()

    if not repository_path.is_relative_to(extracted_root):
        raise ValueError("Invalid repository name.")

    if not repository_path.is_dir():
        raise FileNotFoundError("Repository not found.")

    modules = []

    for file_path in sorted(repository_path.rglob("*.py")):

        try:
            source_code = file_path.read_text(
                encoding="utf-8",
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

            relative_path = (
    file_path.relative_to(extracted_root).as_posix()
)

            modules.append({
                "file_name": file_path.name,
                "file_path": relative_path,
                "total_lines": len(source_code.splitlines()),
                "functions": functions,
                "classes": classes,
                "imports": imports,
                "total_functions": len(functions),
                "total_classes": len(classes),
                "total_imports": len(imports)
            })

        except (SyntaxError, OSError) as error:
            print(f"Unable to analyze {file_path}: {error}")

    return modules

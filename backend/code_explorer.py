
from pathlib import Path
import ast

EXTRACTED_DIR = Path("extracted")


def get_repository_files(repository_name):
    """Return Python files from the selected repository only."""

    repository_path = (EXTRACTED_DIR / repository_name).resolve()
    extracted_root = EXTRACTED_DIR.resolve()

    if not repository_path.is_relative_to(extracted_root):
        raise ValueError("Invalid repository name.")

    if not repository_path.is_dir():
        raise FileNotFoundError("Repository not found.")

    files = []

    for file_path in repository_path.rglob("*.py"):
        relative_path = file_path.relative_to(extracted_root)

        files.append({
            "file_path": relative_path.as_posix(),
            "file_name": file_path.name
        })

    return sorted(files, key=lambda item: item["file_path"])

def get_file_details(file_path):
    """Return source code and functions/classes with qualified names."""

    file_path = file_path.replace("\\", "/")

    if file_path.startswith("extracted/"):
        file_path = file_path[len("extracted/"):]

    safe_path = (EXTRACTED_DIR / file_path).resolve()
    extracted_root = EXTRACTED_DIR.resolve()

    # Prevent access outside the extracted repository
    if not safe_path.is_relative_to(extracted_root):
        raise ValueError("Invalid file path.")

    if not safe_path.is_file() or safe_path.suffix != ".py":
        raise FileNotFoundError("Python file not found.")

    source_code = safe_path.read_text(
        encoding="utf-8",
        errors="replace"
    )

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
        "file_name": safe_path.name,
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

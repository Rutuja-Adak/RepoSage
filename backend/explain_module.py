
from code_explorer import get_file_details


def explain_module(file_path, repository_name):
    """Return source details for a module in the selected repository."""

    expected_prefix = repository_name + "/"

    if not file_path.startswith(expected_prefix):
        raise ValueError("File does not belong to the selected repository.")

    details = get_file_details(file_path)

    return {
        "file_path": details["file_path"],
        "file_name": details["file_name"],
        "total_lines": details["total_lines"],
        "functions": details["functions"],
        "classes": details["classes"],
        "source_code": details["source_code"]
    }

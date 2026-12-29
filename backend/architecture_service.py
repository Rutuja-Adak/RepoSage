
from pathlib import PurePosixPath

from code_explorer import get_repository_id, list_storage_files


def get_repository_structure(repository_name):
    """Build folder and file structure from Supabase Storage."""

    repository_id = get_repository_id(repository_name)

    stored_files = list_storage_files(repository_id)

    if not stored_files:
        raise FileNotFoundError("Repository not found.")

    root = {
        "name": repository_name,
        "type": "folder",
        "children": []
    }

    for relative_path in stored_files:

        path = PurePosixPath(relative_path)
        current_node = root

        for index, part in enumerate(path.parts):

            is_file = index == len(path.parts) - 1

            existing_node = next(
                (
                    child
                    for child in current_node["children"]
                    if child["name"] == part
                ),
                None
            )

            if existing_node is None:

                if is_file:
                    existing_node = {
                        "name": part,
                        "type": "file",
                        "path": (
                            f"{repository_name}/{path.as_posix()}"
                        )
                    }
                else:
                    existing_node = {
                        "name": part,
                        "type": "folder",
                        "children": []
                    }

                current_node["children"].append(existing_node)

            if not is_file:
                current_node = existing_node

    def sort_tree(node):

        if node["type"] == "folder":

            node["children"].sort(
                key=lambda item: (
                    item["type"] == "file",
                    item["name"].lower()
                )
            )

            for child in node["children"]:
                sort_tree(child)

    sort_tree(root)

    return root

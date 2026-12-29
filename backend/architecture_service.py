
from pathlib import Path

EXTRACTED_DIR = Path("extracted")


def get_repository_structure(repository_name):
    """Build folder and file structure for the selected repository."""

    repository_path = (EXTRACTED_DIR / repository_name).resolve()
    extracted_root = EXTRACTED_DIR.resolve()

    if not repository_path.is_relative_to(extracted_root):
        raise ValueError("Invalid repository name.")

    if not repository_path.is_dir():
        raise FileNotFoundError("Repository not found.")

    def build_tree(directory):
        children = []

        items = sorted(
            directory.iterdir(),
            key=lambda item: (item.is_file(), item.name.lower())
        )

        for item in items:
            if item.is_dir():
                children.append(build_tree(item))

            elif item.is_file():
                children.append({
                    "name": item.name,
                    "type": "file",
                    "path": item.relative_to(extracted_root).as_posix()
                })

        return {
            "name": directory.name,
            "type": "folder",
            "children": children
        }

    return build_tree(repository_path)

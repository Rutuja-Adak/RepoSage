
import zipfile
import shutil
from pathlib import Path, PurePosixPath

UPLOAD_DIR = Path("uploads")
EXTRACT_DIR = Path("extracted")


def extract_project(zip_path):

    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)

    # ======================================
    # 1. READ AND VALIDATE ZIP
    # ======================================

    with zipfile.ZipFile(zip_path, "r") as zip_ref:

        zip_names = zip_ref.namelist()

        if not zip_names:
            raise ValueError("Uploaded ZIP is empty.")

        top_level_names = set()

        for name in zip_names:

            normalized_name = name.replace("\\", "/")
            member_path = PurePosixPath(normalized_name)

            if (
                member_path.is_absolute()
                or ".." in member_path.parts
            ):
                raise ValueError("ZIP contains an invalid file path.")

            if member_path.parts:
                top_level_names.add(member_path.parts[0])

        if len(top_level_names) != 1:
            raise ValueError(
                "ZIP must contain exactly one top-level repository folder."
            )

        repository_name = next(iter(top_level_names))

        if repository_name.startswith("."):
            raise ValueError("Invalid repository folder name.")

        repository_path = EXTRACT_DIR / repository_name

        # ======================================
        # 2. REMOVE ONLY THIS REPOSITORY
        # ======================================

        if repository_path.exists():
            shutil.rmtree(repository_path)

        # ======================================
        # 3. EXTRACT NEW REPOSITORY
        # ======================================

        print("REPOSITORY NAME:", repository_name)

        zip_ref.extractall(EXTRACT_DIR)

    # ======================================
    # 4. GET PYTHON FILES FROM THIS REPOSITORY
    # ======================================

    python_files = list(repository_path.rglob("*.py"))

    print("EXTRACTED LOCATION:", repository_path.resolve())
    print("PYTHON FILES FOUND:", len(python_files))

    return python_files

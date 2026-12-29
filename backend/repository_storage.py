
from pathlib import PurePosixPath

from supabase_client import supabase


BUCKET_NAME = "repositories"


def validate_storage_path(file_path):
    """Validate a repository file path before accessing storage."""

    path = PurePosixPath(file_path)

    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Invalid repository file path.")

    if not path.parts:
        raise ValueError("File path cannot be empty.")

    return path.as_posix()


def upload_repository_file(storage_path, file_content):
    """Upload a repository file to Supabase Storage."""

    storage_path = validate_storage_path(storage_path)

    result = supabase.storage.from_(BUCKET_NAME).upload(
        path=storage_path,
        file=file_content,
        file_options={
            "content-type": "application/octet-stream",
            "upsert": "true"
        }
    )

    return result


def download_repository_file(storage_path):
    """Download a repository file from Supabase Storage."""

    storage_path = validate_storage_path(storage_path)

    return supabase.storage.from_(BUCKET_NAME).download(storage_path)


def delete_repository_files(storage_paths):
    """Delete repository files from Supabase Storage."""

    safe_paths = [
        validate_storage_path(path)
        for path in storage_paths
    ]

    if not safe_paths:
        return None

    return supabase.storage.from_(BUCKET_NAME).remove(safe_paths)


def list_repository_files(repository_id):
    """List files stored under a repository ID."""

    return supabase.storage.from_(BUCKET_NAME).list(
        str(repository_id)
    )


from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import zipfile
import io
from pathlib import PurePosixPath
import os
import tempfile
import gc
from supabase_client import supabase
from pathlib import Path
import shutil
import re

from advanced_search import search_repository
from retrieval import search_code, search_related_code
from code_explorer import get_repository_files, get_file_details
from code_parser import parse_project
from architecture_service import get_repository_structure
from embedding import generate_embeddings
from vector_store import (
    store_code_chunks,
    store_function_relationships
)
from module_analyzer import analyze_python_modules
from llm import generate_answer
from module_explainer import explain_module
from repository_storage import upload_repository_file
from relationship_service import (
    get_all_relationships,
    get_function_dependencies,
    get_function_callers,
    get_function_impact
)


def get_repository_by_id(repository_id):

    response = (
        supabase
        .table("repositories")
        .select("*")
        .eq("id", repository_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=404,
            detail="Repository not found."
        )

    return response.data[0]


# ==========================================
# RECURSIVE DEPENDENCY RETRIEVAL
# ==========================================

def collect_dependency_results(
    initial_functions,
    repository_id,
    exclude_guest=False,
    max_depth=3
):
    queue = []
    visited = set()
    dependency_results = []

    for function in initial_functions:
        queue.append((
            function.get("qualified_name") or function["name"],
            function["file_path"],
            0
        ))

    while queue:

        current_name, current_file, depth = queue.pop(0)

        current_key = (current_name, current_file)

        if current_key in visited:
            continue

        visited.add(current_key)

        if depth >= max_depth:
            continue

        try:
            dependencies = get_function_dependencies(
                current_name,
                repository_id
            )

            unique_dependencies = {}

            for dependency in dependencies:

                callee_name = (
                    dependency.get("target_qualified_name")
                    or dependency["callee"]
                )

                key = (
                    callee_name,
                    dependency.get("target_file")
                )

                unique_dependencies[key] = dependency

            for dependency in unique_dependencies.values():

                callee_name = (
                    dependency.get("target_qualified_name")
                    or dependency["callee"]
                )

                target_file = dependency.get("target_file")

                if not target_file:
                    continue

                callee_file = target_file.replace("\\", "/")

                if callee_file.startswith("extracted/"):
                    callee_file = callee_file[len("extracted/"):]

                dependency_key = (callee_name, callee_file)

                if dependency_key in visited:
                    continue

                if exclude_guest and (
                    "guest" in callee_name.lower()
                    or "guest" in callee_file.lower()
                ):
                    continue

                file_details = get_file_details(callee_file)

                function_info = next(
                    (
                        item
                        for item in file_details["functions"]
                        if item.get("qualified_name") == callee_name
                    ),
                    None
                )

                # Fallback for older database records
                if not function_info:

                    matching_functions = [
                        item
                        for item in file_details["functions"]
                        if item["name"] == dependency["callee"]
                    ]

                    if len(matching_functions) == 1:
                        function_info = matching_functions[0]

                if not function_info:
                    continue

                start_line = function_info["start_line"]
                end_line = function_info["end_line"]

                source_lines = file_details["source_code"].splitlines()

                function_code = "\n".join(
                    source_lines[start_line - 1:end_line]
                )

                dependency_results.append({
                    "type": "function",
                    "name": function_info["name"],
                    "qualified_name": function_info.get(
                        "qualified_name",
                        function_info["name"]
                    ),
                    "file_path": callee_file,
                    "start_line": start_line,
                    "end_line": end_line,
                    "code": function_code,
                    "retrieval_type": "dependency",
                    "relationship_depth": depth + 1
                })

                queue.append((
                    function_info.get("qualified_name")
                    or function_info["name"],
                    callee_file,
                    depth + 1
                ))

                visited.add(dependency_key)

        except Exception as error:
            print(
                "Dependency retrieval error:",
                current_name,
                error
            )

    return dependency_results


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="RepoSage API",
    description="AI-powered Python Codebase Assistant",
    version="1.0.0"
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "https://repo-sage-git-main-developer-53dd.vercel.app",
        "https://repo-sage-dbbm3fm21-developer-53dd.vercel.app",
        "https://reposage-frontend-rho.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# UPLOAD DIRECTORY
# ==========================================

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


# ==========================================
# REQUEST MODELS
# ==========================================

class ChatRequest(BaseModel):
    question: str
    repository_id: str


# ==========================================
# HOME ENDPOINT
# ==========================================

@app.get("/")
def home():
    return {
        "message": "Welcome to RepoSage!",
        "status": "Backend is running successfully"
    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# ==========================================
# PROJECT UPLOAD ENDPOINT
# ==========================================

@app.post("/upload")
async def upload_project(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=400,
            detail="Only ZIP files are supported."
        )

    temp_zip_path = None

    try:
        # 1. Save uploaded ZIP to disk in small pieces
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".zip"
        ) as temp_zip:

            temp_zip_path = temp_zip.name

            while True:
                upload_chunk = await file.read(1024 * 1024)

                if not upload_chunk:
                    break

                temp_zip.write(upload_chunk)

                del upload_chunk

        if os.path.getsize(temp_zip_path) == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded ZIP is empty."
            )

        # 2. Open ZIP directly from disk
        with zipfile.ZipFile(temp_zip_path, "r") as zip_ref:

            zip_infos = zip_ref.infolist()

            if not zip_infos:
                raise HTTPException(
                    status_code=400,
                    detail="The uploaded ZIP is empty."
                )

            top_level_names = set()

            # Validate all ZIP paths
            for zip_info in zip_infos:

                normalized_name = zip_info.filename.replace("\\", "/")
                member_path = PurePosixPath(normalized_name)

                if (
                    member_path.is_absolute()
                    or ".." in member_path.parts
                    or "\x00" in normalized_name
                    or (
                        member_path.parts
                        and ":" in member_path.parts[0]
                    )
                ):
                    raise HTTPException(
                        status_code=400,
                        detail="ZIP contains an invalid file path."
                    )

                if member_path.parts:
                    top_level_names.add(member_path.parts[0])

            if len(top_level_names) != 1:
                raise HTTPException(
                    status_code=400,
                    detail="ZIP must contain one top-level repository folder."
                )

            repository_name = next(iter(top_level_names))

            if repository_name.startswith("."):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid repository folder name."
                )

            # 3. Create or find repository record
            repository_response = (
                supabase
                .table("repositories")
                .upsert(
                    {"repo_name": repository_name},
                    on_conflict="repo_name"
                )
                .execute()
            )

            repository_data = repository_response.data

            if not repository_data:
                raise HTTPException(
                    status_code=500,
                    detail="Could not create or find repository."
                )

            repository_id = repository_data[0]["id"]

            print("REPOSITORY NAME:", repository_name)
            print("REPOSITORY ID:", repository_id)

            # 4. Keep only Python source files in memory.
            # Upload all files individually to Supabase Storage.
            source_files = {}
            total_files = 0
            python_file_count = 0

            for zip_info in zip_infos:

                if zip_info.is_dir():
                    continue

                normalized_name = zip_info.filename.replace("\\", "/")
                member_path = PurePosixPath(normalized_name)

                if not member_path.parts:
                    continue

                if member_path.parts[0] != repository_name:
                    continue

                relative_parts = member_path.parts[1:]

                if not relative_parts:
                    continue

                relative_path = PurePosixPath(
                    *relative_parts
                ).as_posix()

                storage_path = (
                    f"{repository_id}/{relative_path}"
                )

                # Read only the current file
                with zip_ref.open(zip_info, "r") as member:
                    file_content = member.read()

                # Upload immediately instead of retaining all files
                upload_repository_file(
                    storage_path,
                    file_content
                )

                total_files += 1

                # Retain Python files only for AST parsing
                if relative_path.lower().endswith(".py"):
                    python_file_count += 1

                    file_path = (
                        f"{repository_name}/{relative_path}"
                    )

                    source_files[file_path] = file_content.decode(
                        "utf-8",
                        errors="replace"
                    )

                del file_content

            print("TOTAL FILES:", total_files)
            print("PYTHON FILES:", len(source_files))

            if not source_files:
                raise HTTPException(
                    status_code=400,
                    detail="No Python files found in this ZIP."
                )

            print("Repository files uploaded to Supabase Storage.")

        # ZIP file is now closed
        gc.collect()

        # 5. Parse Python source code
        chunks, relationships = parse_project(source_files)

        print("TOTAL CODE CHUNKS:", len(chunks))
        print("FUNCTION RELATIONSHIPS FOUND:", len(relationships))

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No functions or classes found."
            )

        # 6. Release source dictionary after parsing
        del source_files
        gc.collect()

        # 7. Delete previous indexed records
        supabase.table("code_chunks").delete().eq(
            "repository_id",
            repository_id
        ).execute()

        supabase.table("function_relationships").delete().eq(
            "repository_id",
            repository_id
        ).execute()

        # 8. Generate embeddings and store in batches of 10
        stored_chunks = store_code_chunks(
            chunks,
            None,
            repository_id
        )

        # 9. Store function relationships
        stored_relationships = store_function_relationships(
            relationships,
            repository_id
        )

        # 10. Prepare response
        response_data = {
            "message": "Repository processed successfully!",
            "repository_name": repository_name,
            "repository_id": repository_id,
            "total_files": total_files,
            "total_python_files": python_file_count,
            "total_chunks": len(chunks),
            "stored_chunks": stored_chunks,
            "stored_relationships": stored_relationships
        }

        print("REPOSITORY PROCESSED SUCCESSFULLY!")

        return response_data

    except HTTPException:
        raise

    except Exception as error:

        print("UPLOAD ERROR:", error)

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:
        # Always remove temporary ZIP file
        if temp_zip_path and os.path.exists(temp_zip_path):
            os.remove(temp_zip_path)

        await file.close()
        gc.collect()

# ==========================================
# AI CHAT ENDPOINT
# ==========================================

@app.post("/chat")
def chat(request: ChatRequest):

    question = request.question.strip()

    repository = get_repository_by_id(
        request.repository_id
    )

    repository_id = repository["id"]
    repository_name = repository["repo_name"]

    # ======================================
    # 1. DETECT ENDPOINT PATH
    # ======================================

    endpoint_paths = re.findall(
        r"/[A-Za-z0-9_{}./-]+",
        question
    )

    endpoint_path = None

    if endpoint_paths:
        endpoint_path = endpoint_paths[0].rstrip(
            ".,;:!?)]}"
        )

    # ======================================
    # 2. DETECT GUEST EXCLUSION REQUEST
    # ======================================

    exclude_guest = bool(
        re.search(
            r"\b(exclude|excluding|omit|without|ignore)\b.{0,50}\bguest\b",
            question,
            re.IGNORECASE
        )
    )

    # ======================================
    # 3. EXACT ENDPOINT RETRIEVAL
    # ======================================

    endpoint_results = []

    if endpoint_path:

        try:
            endpoint_search = search_repository(
                query=endpoint_path,
                repository_name=repository_name,
                repository_id=repository_id,
                search_type="all",
                limit=20
            )

            endpoint_results = [
                item
                for item in endpoint_search.get("results", [])
                if item.get("type") == "endpoint"
            ]

        except Exception as error:
            print("Endpoint retrieval error:", error)

    print("\n--- EXACT ENDPOINT RESULTS ---")

    for item in endpoint_results:
        print(
            item["name"],
            item["endpoint"],
            item["file_path"]
        )

    # ======================================
    # 4. DETECT EXACT FUNCTION NAME
    # ======================================

    function_match = re.search(
        r"`([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)`"
        r"|\b([A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+)\b"
        r"|\b(?:function|method)\s+([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\b"
        r"|\bimplementation\s+(?:of|for)\s+([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\b"
        r"|\b(?:calls?|callers?)\s+(?:of|for|to)\s+([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\b"
        r"|\bcalling\s+([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\b",
        question,
        re.IGNORECASE
    )

    function_results = []

    if function_match:

        function_name = next(
            (
                group
                for group in function_match.groups()
                if group
            ),
            None
        )

        print("FUNCTION MATCHED:", function_name)

        if function_name:

            # Support qualified names such as UserService.save
            short_function_name = function_name.split(".")[-1]

            try:
                function_search = search_repository(
                    query=short_function_name,
                    repository_name=repository_name,
                    repository_id=repository_id,
                    search_type="functions",
                    limit=20
                )

                print("FUNCTION SEARCH OUTPUT:", function_search)

                candidates = [
                    item
                    for item in function_search.get("results", [])
                    if item.get("name") == short_function_name
                ]

                for candidate in candidates:

                    file_details = get_file_details(
                        candidate["file_path"]
                    )

                    print(
                        "GETTING FILE DETAILS:",
                        candidate["file_path"]
                    )

                    # First try exact qualified-name matching
                    if "." in function_name:

                        function_info = next(
                            (
                                item
                                for item in file_details["functions"]
                                if item.get("qualified_name") == function_name
                            ),
                            None
                        )

                    else:

                        matching_functions = [
                            item
                            for item in file_details["functions"]
                            if item["name"] == short_function_name
                        ]

                        function_info = (
                            matching_functions[0]
                            if len(matching_functions) == 1
                            else None
                        )

                    # Fallback for older/simple function searches
                    if not function_info:

                        matching_functions = [
                            item
                            for item in file_details["functions"]
                            if item["name"] == short_function_name
                        ]

                        if len(matching_functions) == 1:
                            function_info = matching_functions[0]

                    if not function_info:
                        continue

                    start_line = function_info["start_line"]
                    end_line = function_info["end_line"]

                    source_lines = file_details["source_code"].splitlines()

                    function_code = "\n".join(
                        source_lines[start_line - 1:end_line]
                    )

                    function_results.append({
                        "type": "function",
                        "name": function_info["name"],
                        "qualified_name": function_info.get(
                            "qualified_name",
                            function_info["name"]
                        ),
                        "file_path": candidate["file_path"],
                        "start_line": start_line,
                        "end_line": end_line,
                        "code": function_code,
                        "retrieval_type": "exact_function"
                    })

            except Exception as error:
                print(
                    "Exact function retrieval error:",
                    error
                )

    print("\n--- EXACT FUNCTION RESULTS ---")

    for item in function_results:
        print(
            item["name"],
            item.get("qualified_name"),
            item["file_path"],
            item["start_line"],
            item["end_line"]
        )

    # ======================================
    # 5. RETRIEVE DIRECT CALLERS
    # ======================================

    caller_results = []
    excluded_guest_callers = []

    if function_results:

        for function in function_results:

            target_name = (
                function.get("qualified_name")
                or function["name"]
            )

            callers = get_function_callers(
                target_name,
                repository_id
            )

            for caller in callers:

                caller_name = caller["caller"]

                caller_qualified_name = (
                    caller.get("caller_qualified_name")
                    or caller_name
                )

                caller_file = caller["source_file"].replace(
                    "\\", "/"
                )

                # Remove leading extracted/ directory
                if caller_file.startswith("extracted/"):
                    caller_file = caller_file[len("extracted/"):]

                # Exclude guest callers when requested
                if exclude_guest and (
                    "guest" in caller_qualified_name.lower()
                    or "guest" in caller_file.lower()
                ):

                    excluded_guest_callers.append({
                        "name": caller_qualified_name,
                        "file_path": caller_file,
                        "line_number": caller.get("line_number"),
                        "calls": target_name
                    })

                    continue

                try:
                    file_details = get_file_details(caller_file)

                    # Match using qualified name first
                    caller_info = next(
                        (
                            item
                            for item in file_details["functions"]
                            if item.get("qualified_name")
                            == caller_qualified_name
                        ),
                        None
                    )

                    # Fallback for older database records
                    if not caller_info:

                        matching_functions = [
                            item
                            for item in file_details["functions"]
                            if item["name"] == caller_name
                        ]

                        if len(matching_functions) == 1:
                            caller_info = matching_functions[0]

                    if not caller_info:
                        continue

                    start_line = caller_info["start_line"]
                    end_line = caller_info["end_line"]

                    source_lines = file_details["source_code"].splitlines()

                    caller_code = "\n".join(
                        source_lines[start_line - 1:end_line]
                    )

                    caller_results.append({
                        "type": "function",
                        "name": caller_info["name"],
                        "qualified_name": caller_info.get(
                            "qualified_name",
                            caller_name
                        ),
                        "file_path": caller_file,
                        "start_line": start_line,
                        "end_line": end_line,
                        "code": caller_code,
                        "retrieval_type": "direct_caller",
                        "relationship_depth": 1
                    })

                except Exception as error:
                    print(
                        "Caller retrieval error:",
                        caller_qualified_name,
                        error
                    )

    # ======================================
    # REMOVE DUPLICATE CALLER RECORDS
    # ======================================

    unique_callers = []
    seen_callers = set()

    for caller in caller_results:

        key = (
            caller.get("qualified_name") or caller["name"],
            caller["file_path"],
            caller["start_line"],
            caller["end_line"]
        )

        if key not in seen_callers:
            seen_callers.add(key)
            unique_callers.append(caller)

    caller_results = unique_callers

    print("\n--- DIRECT CALLER RESULTS ---")

    for item in caller_results:
        print(
            item.get("qualified_name"),
            item["file_path"]
        )

    # ======================================
    # 6. RETRIEVE RECURSIVE DEPENDENCIES
    # ======================================

    dependency_results = collect_dependency_results(
        caller_results,
        repository_id=repository_id,
        exclude_guest=exclude_guest,
        max_depth=3
    )

    print("\n--- DEPENDENCY RESULTS ---")

    for item in dependency_results:
        print(
            item["name"],
            item.get("qualified_name"),
            item["file_path"],
            "Depth:",
            item["relationship_depth"]
        )

    # ======================================
    # 7. SEMANTIC RETRIEVAL
    # ======================================

    semantic_results = search_code(
        question,
        repository_id=repository_id,
        match_count=10
    )

    if exclude_guest:

        semantic_results = [
            item
            for item in semantic_results
            if (
                "guest" not in item.get("name", "").lower()
                and "guest" not in item.get("file_path", "").lower()
            )
        ]

    print("\n--- SEMANTIC RESULTS ---")

    for item in semantic_results:
        print(
            item["name"],
            item["file_path"]
        )

    # ======================================
    # 8. COMBINE RETRIEVAL SEEDS
    # ======================================

    retrieval_seeds = (
        function_results
        + caller_results
        + dependency_results
        + endpoint_results
        + semantic_results
    )

    # ======================================
    # 9. FIND RELATED CODE
    # ======================================

    related_results = search_related_code(
        retrieval_seeds,
        repository_id=repository_id,
        max_depth=2,
        max_related=20,
        exclude_guest=exclude_guest
    )

    print("\n--- RELATED RESULTS ---")

    for item in related_results:
        print(
            item["name"],
            item["file_path"]
        )

    # ======================================
    # 10. COMBINE ALL RETRIEVED CODE
    # ======================================

    results = (
        function_results
        + caller_results
        + dependency_results
        + endpoint_results
        + semantic_results
        + related_results
    )

    # ======================================
    # 11. EXCLUDE GUEST WORKFLOW CODE
    # ======================================

    if exclude_guest:

        results = [
            item
            for item in results
            if (
                "guest" not in item.get("file_path", "").lower()
                and "guest" not in item.get("name", "").lower()
                and "guest" not in item.get(
                    "qualified_name", ""
                ).lower()
            )
        ]

    # ======================================
    # 12. REMOVE DUPLICATE SOURCE RECORDS
    # ======================================

    unique_results = []
    seen_results = set()

    for result in results:

        file_path = result.get("file_path", "")

        normalized_path = file_path.replace("\\", "/")

        if normalized_path.startswith("extracted/"):
            normalized_path = normalized_path[len("extracted/"):]

        source_key = (
            normalized_path,
            result.get("qualified_name") or result.get("name"),
            result.get("start_line"),
            result.get("end_line")
        )

        if source_key in seen_results:
            continue

        seen_results.add(source_key)
        unique_results.append(result)

    results = unique_results

    print("\n--- FINAL RETRIEVED RESULTS ---")

    for item in results:
        print(
            item.get("qualified_name") or item.get("name"),
            item.get("file_path"),
            item.get("retrieval_type", "semantic")
        )

    # ======================================
    # 13. BUILD AI CONTEXT
    # ======================================

    context_parts = []

    for result in results:

        context_parts.append(f"""
Retrieval type: {result.get("retrieval_type", "semantic")}
Relationship depth: {result.get("relationship_depth", 0)}

File: {result.get("file_path")}
Function/Class: {result.get("qualified_name") or result.get("name")}
Lines: {result.get("start_line")} - {result.get("end_line")}

Code:
{result.get("code", "")}

-------------------------
""")

    context = "\n".join(context_parts)

    # Include information about intentionally excluded guest callers
    if excluded_guest_callers:

        excluded_context = "\n".join(
            f"- {item['name']} in {item['file_path']} "
            f"(call line: {item['line_number']}) calls {item['calls']}."
            for item in excluded_guest_callers
        )

        context += f"""

GUEST WORKFLOW EXCLUSIONS:
The following functions were found as callers but intentionally excluded
because the user requested guest workflow exclusion:

{excluded_context}

Do not claim that no guest callers exist.
Clearly distinguish excluded callers from included callers.
"""

    # ======================================
    # 14. GENERATE AI ANSWER
    # ======================================

    if not results:

        answer = (
            "I could not find relevant source code for this question. "
            "Please verify the endpoint path or repository contents."
        )

    else:

        answer = generate_answer(
            question,
            context
        )

    # ======================================
    # 15. BUILD SOURCE REFERENCES
    # ======================================

    sources = []
    seen_sources = set()

    for result in results:

        name = result.get("name", "")

        if not name:
            continue

        pattern = (
            r"(?<!\w)"
            + re.escape(name)
            + r"(?!\w)"
        )

        if not re.search(
            pattern,
            answer,
            re.IGNORECASE
        ):
            continue

        source_key = (
            result.get("file_path"),
            result.get("qualified_name") or name,
            result.get("start_line"),
            result.get("end_line")
        )

        if source_key in seen_sources:
            continue

        seen_sources.add(source_key)

        sources.append({
            "name": name,
            "qualified_name": result.get("qualified_name"),
            "file": result.get("file_path"),
            "start_line": result.get("start_line"),
            "end_line": result.get("end_line"),
            "similarity": result.get("similarity"),
            "retrieval_type": result.get(
                "retrieval_type",
                "semantic"
            ),
            "relationship_depth": result.get(
                "relationship_depth",
                0
            )
        })

    # ======================================
    # 16. RETURN RESPONSE
    # ======================================

    return {
        "question": question,
        "answer": answer,
        "sources": sources
    }


# ==========================================
# RELATIONSHIPS ENDPOINT
# ==========================================

@app.get("/relationships")
def relationships(repository_id: str):

    repository = get_repository_by_id(repository_id)

    return {
        "relationships": get_all_relationships(
            repository["id"]
        )
    }


# ==========================================
# FUNCTION DEPENDENCIES ENDPOINT
# ==========================================

@app.get("/dependencies/{function_name}")
def dependencies(function_name: str, repository_id: str):

    repository = get_repository_by_id(repository_id)

    return {
        "function": function_name,
        "dependencies": get_function_dependencies(
            function_name,
            repository["id"]
        )
    }


# ==========================================
# FUNCTION CALLERS ENDPOINT
# ==========================================

@app.get("/callers/{function_name}")
def callers(function_name: str, repository_id: str):

    repository = get_repository_by_id(repository_id)

    return {
        "function": function_name,
        "callers": get_function_callers(
            function_name,
            repository["id"]
        )
    }


# ==========================================
# CHANGE IMPACT ANALYSIS ENDPOINT
# ==========================================

@app.get("/impact/{function_name}")
def analyze_function_impact(
    function_name: str,
    repository_id: str
):

    try:
        repository = get_repository_by_id(repository_id)

        return get_function_impact(
            function_name,
            repository["id"]
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# REPOSITORY FILES ENDPOINT
# ==========================================

@app.get("/repository/files")
def list_repository_files(repository_name: str):

    try:
        files = get_repository_files(repository_name)

        return {
            "repository_name": repository_name,
            "total_files": len(files),
            "files": files
        }

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# READ SOURCE CODE ENDPOINT
# ==========================================

@app.get("/repository/file")
def read_repository_file(
    file_path: str,
    repository_name: str
):
    try:
        # Normalize file path
        normalized_path = file_path.replace("\\", "/")

        path = PurePosixPath(normalized_path)

        # Validate file path
        if (
            path.is_absolute()
            or ".." in path.parts
            or len(path.parts) < 2
        ):
            raise ValueError("Invalid file path.")

        # Verify repository ownership
        if path.parts[0] != repository_name:
            raise ValueError(
                "File does not belong to the selected repository."
            )

        # Retrieve source code from Supabase Storage
        return get_file_details(normalized_path)

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# REPOSITORY ARCHITECTURE ENDPOINT
# ==========================================

@app.get("/repository/structure")
def repository_structure(repository_name: str):

    try:
        return get_repository_structure(repository_name)

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# MODULE ANALYSIS ENDPOINT
# ==========================================

@app.get("/repository/modules")
def get_repository_modules(repository_name: str):

    try:
        modules = analyze_python_modules(repository_name)

        return {
            "repository_name": repository_name,
            "total_modules": len(modules),
            "modules": modules
        }

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# AI MODULE EXPLANATION ENDPOINT
# ==========================================

@app.get("/repository/explain-module")
def explain_repository_module(
    file_path: str,
    repository_name: str
):

    try:
        result = explain_module(
            file_path,
            repository_name
        )

        return result

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# ADVANCED SEARCH ENDPOINT
# ==========================================

@app.get("/search")
def advanced_repository_search(
    q: str,
    repository_name: str,
    repository_id: str,
    search_type: str = "all",
    limit: int = 50
):

    allowed_types = [
        "all",
        "files",
        "functions",
        "classes",
        "keywords",
        "semantic"
    ]

    if search_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid search type. Choose from: {allowed_types}"
        )

    if limit < 1 or limit > 200:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 200."
        )

    try:
        repository = get_repository_by_id(repository_id)

        if repository["repo_name"] != repository_name:
            raise HTTPException(
                status_code=400,
                detail="Repository name and ID do not match."
            )

        return search_repository(
            query=q,
            repository_name=repository_name,
            repository_id=repository_id,
            search_type=search_type,
            limit=limit
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# LIST REPOSITORIES ENDPOINT
# ==========================================

@app.get("/repositories")
def list_repositories():

    response = (
        supabase
        .table("repositories")
        .select("id, repo_name, created_at")
        .order("created_at", desc=True)
        .execute()
    )

    repositories = response.data or []

    return {
        "total_repositories": len(repositories),
        "repositories": repositories
    }

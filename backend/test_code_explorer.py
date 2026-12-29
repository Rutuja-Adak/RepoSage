
from code_explorer import get_repository_files, get_file_details

files = get_repository_files()

print("TOTAL PYTHON FILES:", len(files))

for file in files[:5]:
    print(file["file_path"])

if files:
    details = get_file_details(files[0]["file_path"])

    print("\nFIRST FILE DETAILS")
    print("File:", details["file_name"])
    print("Total lines:", details["total_lines"])
    print("Functions:", details["functions"])
    print("Classes:", details["classes"])

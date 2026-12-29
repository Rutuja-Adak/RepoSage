from relationship_service import (
    get_all_relationships,
    get_function_dependencies,
    get_function_callers
)

relationships = get_all_relationships()

print("Total relationships:", len(relationships))

print("\nFunctions called by upload_pdf:")

dependencies = get_function_dependencies("upload_pdf")

for item in dependencies:
    print(item["caller"], "calls", item["callee"])
    print("Target file:", item["target_file"])


print("\nFunctions that call generate_embeddings:")

callers = get_function_callers("generate_embeddings")

for item in callers:
    print(item["caller"], "calls", item["callee"])
    print("Source file:", item["source_file"])
from relationship_service import get_all_relationships

relationships = get_all_relationships()

callers_map = {}

for item in relationships:
    callers_map.setdefault(item["callee"], []).append(item["caller"])

for function, callers in callers_map.items():
    for caller in callers:
        indirect_callers = callers_map.get(caller, [])

        if indirect_callers:
            print(f"\nFunction: {function}")
            print(f"Direct caller: {caller}")
            print(f"Indirect callers: {indirect_callers}")
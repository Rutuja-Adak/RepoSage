
from module_analyzer import analyze_python_modules

modules = analyze_python_modules()

print("TOTAL MODULES:", len(modules))

for module in modules[:5]:
    print("\n" + "=" * 50)
    print("FILE:", module["file_name"])
    print("PATH:", module["file_path"])
    print("TOTAL LINES:", module["total_lines"])
    print("FUNCTIONS:", module["functions"])
    print("CLASSES:", module["classes"])
    print("IMPORTS:", module["imports"])
    print("TOTAL FUNCTIONS:", module["total_functions"])
    print("TOTAL CLASSES:", module["total_classes"])

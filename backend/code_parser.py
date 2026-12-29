
import ast


def get_qualified_name(scope_stack, name):
    return ".".join(scope_stack + [name])


def parse_python_file(file_path, source_code):
    code_chunks = []

    try:
        tree = ast.parse(source_code)

        class DefinitionVisitor(ast.NodeVisitor):

            def __init__(self):
                self.scope_stack = []

            def visit_ClassDef(self, node):
                qualified_name = get_qualified_name(
                    self.scope_stack, node.name
                )

                code_chunks.append({
                    "type": "class",
                    "name": node.name,
                    "qualified_name": qualified_name,
                    "file": file_path,
                    "start_line": node.lineno,
                    "end_line": node.end_lineno,
                    "code": ast.get_source_segment(source_code, node)
                })

                self.scope_stack.append(node.name)
                self.generic_visit(node)
                self.scope_stack.pop()

            def visit_FunctionDef(self, node):
                self.process_function(node)

            def visit_AsyncFunctionDef(self, node):
                self.process_function(node)

            def process_function(self, node):
                qualified_name = get_qualified_name(
                    self.scope_stack, node.name
                )

                code_chunks.append({
                    "type": "function",
                    "name": node.name,
                    "qualified_name": qualified_name,
                    "file": file_path,
                    "start_line": node.lineno,
                    "end_line": node.end_lineno,
                    "code": ast.get_source_segment(source_code, node)
                })

                self.scope_stack.append(node.name)

                for statement in node.body:
                    self.visit(statement)

                self.scope_stack.pop()

        visitor = DefinitionVisitor()
        visitor.visit(tree)

    except SyntaxError as error:
        print(f"Could not parse {file_path}: {error}")

    return code_chunks


def extract_function_calls(file_path, source_code):
    relationships = []

    try:
        tree = ast.parse(source_code)

        class FunctionCallVisitor(ast.NodeVisitor):

            def __init__(self):
                self.scope_stack = []

            def visit_ClassDef(self, node):
                self.scope_stack.append(node.name)
                self.generic_visit(node)
                self.scope_stack.pop()

            def visit_FunctionDef(self, node):
                self.process_function(node)

            def visit_AsyncFunctionDef(self, node):
                self.process_function(node)

            def process_function(self, node):
                self.scope_stack.append(node.name)

                for statement in node.body:
                    self.visit(statement)

                self.scope_stack.pop()

            def visit_Call(self, node):
                if self.scope_stack:

                    if isinstance(node.func, ast.Name):
                        called_function = node.func.id

                    elif isinstance(node.func, ast.Attribute):
                        called_function = node.func.attr

                    else:
                        called_function = None

                    if called_function:
                        relationships.append({
                            "caller": self.scope_stack[-1],
                            "caller_qualified_name": ".".join(
                                self.scope_stack
                            ),
                            "callee": called_function,
                            "call_expression": ast.get_source_segment(
                                source_code, node.func
                            ),
                            "file": file_path,
                            "line": node.lineno
                        })

                self.generic_visit(node)

        visitor = FunctionCallVisitor()
        visitor.visit(tree)

    except SyntaxError as error:
        print(f"Could not extract calls from {file_path}: {error}")

    return relationships


def parse_project(source_files):
    """
    source_files format:
    {
        "repository/file.py": "Python source code",
        "repository/utils.py": "Python source code"
    }
    """

    all_chunks = []
    all_relationships = []

    # First pass: extract definitions
    for file_path, source_code in source_files.items():
        chunks = parse_python_file(file_path, source_code)
        all_chunks.extend(chunks)

    qualified_index = {}
    simple_name_index = {}

    for chunk in all_chunks:
        if chunk["type"] == "function":

            qualified_index.setdefault(
                chunk["qualified_name"], []
            ).append(chunk)

            simple_name_index.setdefault(
                chunk["name"], []
            ).append(chunk)

    # Second pass: extract and resolve function calls
    seen_relationships = set()

    for file_path, source_code in source_files.items():

        relationships = extract_function_calls(
            file_path, source_code
        )

        for relationship in relationships:

            caller_scope = (
                relationship["caller_qualified_name"].split(".")[:-1]
            )

            callee_name = relationship["callee"]
            matching_functions = []

            for depth in range(len(caller_scope), -1, -1):

                candidate = ".".join(
                    caller_scope[:depth] + [callee_name]
                )

                if candidate in qualified_index:
                    matching_functions = qualified_index[candidate]
                    break

            if not matching_functions:

                candidates = simple_name_index.get(callee_name, [])

                if len(candidates) == 1:
                    matching_functions = candidates

            for target in matching_functions:

                relationship_key = (
                    relationship["caller_qualified_name"],
                    relationship["call_expression"],
                    relationship["file"],
                    relationship["line"],
                    target["file"],
                    target["qualified_name"]
                )

                if relationship_key in seen_relationships:
                    continue

                seen_relationships.add(relationship_key)

                all_relationships.append({
                    **relationship,
                    "target_file": target["file"],
                    "target_start_line": target["start_line"],
                    "target_qualified_name": target["qualified_name"]
                })

    return all_chunks, all_relationships

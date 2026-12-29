
from code_explorer import get_file_details
from llm import generate_answer


def explain_module(file_path, repository_name):
    """
    Generate an AI-powered explanation of a module
    inside the selected repository.
    """

    expected_prefix = repository_name + "/"

    if not file_path.startswith(expected_prefix):
        raise ValueError(
            "File does not belong to the selected repository."
        )

    module = get_file_details(file_path)

    source_code = module["source_code"]

    if not source_code.strip():
        return {
            "file_path": file_path,
            "explanation": "This module contains no source code."
        }

    question = f"""
Analyze the Python module: {file_path}

Provide a structured explanation with these sections:

1. MODULE OVERVIEW
Explain the overall purpose of this module based on its code.

2. KEY RESPONSIBILITIES
Describe the main responsibilities implemented in this file.

3. FUNCTION EXPLANATIONS
Explain each important function, including its purpose,
inputs, outputs and important operations where visible.

4. CLASSES
Explain any classes defined in this module.
If no classes exist, state that clearly.

5. IMPORTS AND DEPENDENCIES
Explain what the imported modules are used for when
their usage is supported by the provided source code.

6. EXECUTION FLOW
Explain how the important operations connect together
based on the code shown.

Do not invent missing implementation details.
Clearly identify anything that cannot be verified.

IMPORTANT:
- Keep the complete explanation concise.
- Explain every function in 2-4 sentences.
- Avoid large Markdown tables.
- Do not repeat information.
- Complete all six sections.
"""

    explanation = generate_answer(
        question=question,
        context=source_code,
        max_completion_tokens=4096
    )

    return {
        "file_path": file_path,
        "file_name": module["file_name"],
        "explanation": explanation
    }

from .llm import generate
from .prompt_loader import format_prompt

def generate_code(task: str, plan: str) -> str:
    full_prompt = format_prompt(
        "coder",
        task_brief=f"План от оркестратора: {plan}\nИсходная задача: {task}"
    )
    return generate(full_prompt)
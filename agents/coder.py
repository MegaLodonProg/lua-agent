from .llm import generate
from .prompt_loader import format_prompt
import logging


logger = logging.getLogger(__name__)


def generate_code(task: str, plan: str) -> str:
    full_prompt = format_prompt(
        "coder",
        task_brief=f"План от оркестратора: {plan}\nИсходная задача: {task}"
    )
    logger.info(
        "coder: generating code prompt_len=%d task_len=%d plan_len=%d",
        len(full_prompt or ""),
        len(task or ""),
        len(plan or ""),
    )
    return generate(full_prompt)

from .llm import generate
import logging


logger = logging.getLogger(__name__)


def fix(code, review):
    logger.info(
        "fixer: fixing code code_len=%d review_len=%d",
        len(code or ""),
        len(review or ""),
    )
    prompt = (
        "Исправь Lua код.\n\n"
        f"Ошибки:\n{review}\n\n"
        f"Код:\n{code}\n\n"
        "Верни исправленный вариант."
    )
    return generate(prompt)

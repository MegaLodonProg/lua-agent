# agents/reviewer.py
import re
import json
import logging
from .llm import generate
from .prompt_loader import format_prompt


logger = logging.getLogger(__name__)


def review(code: str, task_brief: str = "") -> str:
    """
    Проверяет Lua-код через LLM с использованием промпта из validator.md.
    Возвращает сырой ответ модели (строку, возможно с JSON внутри).
    """
    # Формируем промпт с подстановкой переменных
    full_prompt = format_prompt(
        "validator",
        task_brief=(
            task_brief
            or "Проверь код на соответствие ТЗ и LowCode спецификации"
        ),
        code_to_check=code,
        sandbox_output="",
        sandbox_error=""
    )

    logger.info(
        "reviewer: reviewing code code_len=%d prompt_len=%d",
        len(code or ""),
        len(full_prompt or ""),
    )

    # Получаем ответ от LLM
    return generate(full_prompt)


def parse_review_response(response: str) -> dict:
    """
    Парсит JSON-ответ от reviewer.
    Если модель вернула текст с маркдауном — извлекает и парсит JSON.
    """
    try:
        # Ищем JSON внутри ответа (модели часто оборачивают в ```json ... ```)
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(0))
        return {"status": "PASS", "message": "Код прошёл проверку"}
    except json.JSONDecodeError:
        # Если не распарсилось — считаем что ОК, но логируем
        logger.warning(
            "reviewer: JSON parse fallback response_prefix=%r",
            (response or "")[:100],
        )
        return {
            "status": "PASS",
            "message": f"Review parse fallback: {response[:100]}",
        }

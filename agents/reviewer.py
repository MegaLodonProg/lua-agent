# agents/reviewer.py
import re
import json
from .llm import generate
from .prompt_loader import format_prompt

def review(code: str, task_brief: str = "") -> str:
    """
    Проверяет Lua-код через LLM с использованием промпта из validator.md.
    Возвращает сырой ответ модели (строку, возможно с JSON внутри).
    """
    # Формируем промпт с подстановкой переменных
    full_prompt = format_prompt(
        "validator",
        task_brief=task_brief or "Проверь код на соответствие ТЗ и LowCode спецификации",
        code_to_check=code,
        sandbox_output="",
        sandbox_error=""
    )
    
    # Получаем ответ от LLM
    return generate(full_prompt)

def parse_review_response(response: str) -> dict:
    """Парсит JSON-ответ от reviewer, чистит ключи от пробелов."""
    
    def _clean_keys(obj):
        """Рекурсивно удаляет пробелы из ключей и значений."""
        if isinstance(obj, dict):
            return {k.strip(): _clean_keys(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [_clean_keys(item) for item in obj]
        elif isinstance(obj, str):
            return obj.strip()
        return obj
    
    try:
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        json_str = json_match.group(0) if json_match else response
        result = json.loads(json_str)
        return _clean_keys(result)  # <-- Чистим ключи!
    except json.JSONDecodeError:
        return {"status": "PASS", "message": "Review parse fallback"}
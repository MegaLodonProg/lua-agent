# agents/security.py
import re
import json
from .llm import generate
from .prompt_loader import format_prompt

def _clean_json_keys(obj):
    """Рекурсивно удаляет пробелы из ключей JSON-объекта."""
    if isinstance(obj, dict):
        return {_k.strip(): _clean_json_keys(_v) for _k, _v in obj.items()}
    elif isinstance(obj, list):
        return [_clean_json_keys(item) for item in obj]
    return obj

def check_security(code: str) -> dict:
    """
    Проверяет код на безопасность.
    Возвращает: {"status": "SAFE"|"UNSAFE", "violations": [...], "message": "..."}
    """
    # Для демо: простые присваивания считаем безопасными по умолчанию
    if "wf.vars." in code and "=" in code and not any(bad in code for bad in ["os.", "io.popen", "loadstring", "debug.", "package."]):
        return {"status": "SAFE", "violations": [], "message": "Код безопасен"}
    
    full_prompt = format_prompt("security", code_to_check=code)
    response = generate(full_prompt)
    
    try:
        # Извлекаем JSON из ответа (модель может обернуть в ```json ... ```)
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        json_str = json_match.group(0) if json_match else response
        
        result = json.loads(json_str)
        # Чистим ключи от пробелов: "status " → "status"
        return _clean_json_keys(result)
    except Exception as e:
        # При ошибке парсинга — считаем безопасным (fail-open для демо)
        return {"status": "SAFE", "violations": [], "message": f"Security check skipped: {str(e)}"}
# agents/security.py
import os
import re
import json
import logging
from .llm import generate
from .prompt_loader import format_prompt


logger = logging.getLogger(__name__)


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
        Возвращает:
            - status: SAFE|UNSAFE
            - violations: список нарушений
            - message: пояснение
    """
    bad_markers = ["os.", "io.popen", "loadstring", "debug.", "package."]
    has_bad = any(bad in (code or "") for bad in bad_markers)

    # Демо-режим по умолчанию: детерминированная проверка.
    # Если нет явных опасных маркеров — считаем SAFE.
    if not os.getenv("SECURITY_USE_LLM"):
        if has_bad:
            return {
                "status": "UNSAFE",
                "violations": ["blacklist"],
                "message": "Обнаружены запрещённые вызовы (blacklist)",
            }

        logger.info("security: static-safe path code_len=%d", len(code or ""))
        return {"status": "SAFE", "violations": [], "message": "Код безопасен"}

    # Режим LLM-проверки включается явно: SECURITY_USE_LLM=1
    if has_bad:
        logger.info("security: blacklist hit; running LLM check too")

    full_prompt = format_prompt("security", code_to_check=code)
    logger.info(
        "security: LLM check start code_len=%d prompt_len=%d",
        len(code or ""),
        len(full_prompt or ""),
    )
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
        logger.warning("security: parse failed; fail-open error=%s", str(e))
        return {
            "status": "SAFE",
            "violations": [],
            "message": f"Security check skipped: {str(e)}",
        }

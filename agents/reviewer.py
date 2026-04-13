# agents/reviewer.py
from .llm import generate

def review(code: str) -> str:
    """
    Проверяет Lua-код на ошибки.
    Возвращает 'OK' если всё хорошо, или список ошибок.
    """
    prompt = f"""
Проверь Lua код на ошибки.

Правила:
- Используй wf.vars для переменных
- Не используй JsonPath
- Массивы через _utils.array.new()
- Проверь синтаксис и логику

Ответь ТОЛЬКО:
- "OK" если код корректен
- Или список конкретных ошибок, если есть проблемы

Код для проверки:
{code}
"""
    result = generate(prompt)
    return result.strip()

def fix(code: str, review_feedback: str) -> str:
    from .llm import generate
    from .prompt_loader import format_prompt
    
    # Явная инструкция: что значит "исправить формат"
    instruction = f"""
Исправь код согласно фидбеку ревьюера.

КРИТИЧЕСКИЕ ПРАВИЛА LowCode:
1. Не создавай локальные копии: вместо 'local x = wf.vars.y' пиши сразу 'wf.vars.y'
2. Не используй print(), os.*, io.* — только return
3. Функция должна принимать параметры, если они есть во входе, или явно использовать wf.vars
4. Код должен быть в формате lua{{...}}lua

Фидбек ревьюера:
{review_feedback}

Исходный код:
{code}

Исправленный код (только lua{{...}}lua):
"""
    return generate(instruction)
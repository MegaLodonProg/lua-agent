from .llm import generate


def review(code):
    prompt = f"""
    Проверь Lua код.
    
    Найди ошибки:
    - синтаксис
    - логика
    - нарушение правил (wf.vars, JsonPath)
    
    Ответь:
    OK или список ошибок
    
    Код:
    {code}
    """
    return generate(prompt)

from .llm import generate


def fix(code, review):
    prompt = f"""
    Исправь Lua код.
    
    Ошибки:
    {review}
    
    Код:
    {code}
    
    Верни исправленный вариант.
    """
    return generate(prompt)
from .llm import generate


def generate_code(task, plan):
    prompt = f"""
    Ты пишешь Lua 5.5 код для LowCode.
    
    Правила:
    - формат lua{{ }}lua
    - использовать wf.vars
    - использовать wf.initVariables
    - без JsonPath
    - массивы через _utils.array.new()
    
    План:
    {plan}
    
    Задача:
    {task}
    
    Отвечай ТОЛЬКО кодом. Без пояснений.
    """
    return generate(prompt)

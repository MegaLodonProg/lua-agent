from .llm import generate
import json


def plan(task, context=""):
    prompt = f"""
    Ты анализируешь задачу для генерации Lua-кода.
    
    Ответь строго в JSON:
    
    Если данных достаточно:
    {{
      "status": "ok",
      "plan": "краткий план решения"
    }}
    
    Если данных НЕ хватает:
    {{
      "status": "need_info",
      "questions": ["вопрос1", "вопрос2", "вопрос3"]
    }}
    
    Правила:
    - максимум 3 вопроса
    - вопросы конкретные и по делу
    - не задавай лишнего
    
    Контекст:
    {context}
    
    Задача:
    {task}
    """
    response = generate(prompt)

    try:
        return json.loads(response)
    except json.JSONDecodeError:
        return {"status": "ok", "plan": response}

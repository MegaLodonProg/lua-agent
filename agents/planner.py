# agents/planner.py
import re
from .llm import generate
from .prompt_loader import format_prompt

def plan(task: str, context: str = "") -> dict:
    # === ЭВРИСТИКА 1: короткий запрос без контекста → спрашиваем ===
    if len(task.split()) < 8 and not context.strip():
        return {
            "status": "need_info",
            "questions": [
                "Какие входные данные использовать (wf.vars.*)?",
                "Что именно должна делать функция?",
                "Какой результат вернуть?"
            ]
        }
    
    # === ЭВРИСТИКА 2: контекст содержит ключевые слова → сразу READY ===
    if context.strip():
        ctx_lower = context.lower()
        keywords = ['вход:', 'выход:', 'результат:', 'wf.vars', 'функция', 'верни', 'сумма', 'массив']
        if any(kw in ctx_lower for kw in keywords):
            # Формируем план из контекста — модель не нужна
            plan_text = (
                f"ЦЕЛЬ: {task}\n"
                f"ВХОД: {context}\n"
                f"ВЫХОД: результат вычисления\n"
                f"ЛОГИКА: использовать wf.vars, формат lua{{...}}lua\n"
                f"ОГРАНИЧЕНИЯ: LowCode 5.5, индексация с 1, _utils.array для массивов"
            )
            return {"status": "ok", "plan": plan_text}
    
    # === Фоллбэк: спрашиваем модель (если контекст есть, но не содержит ключевых слов) ===
    full_prompt = format_prompt(
        "orchestrator",
        user_input=task,
        clarification_history=context if context else "(пусто, первая итерация)"
    )
    
    # Отладочное логирование (раскомментируй при необходимости)
    # print(f"DEBUG: user_input={task[:50]}...")
    # print(f"DEBUG: clarification_history={context[:100] if context else '(empty)'}")
    
    response = generate(full_prompt).strip()
    
    # Парсинг ответа модели
    if "CLARIFY" in response.upper():
        questions = []
        q_match = re.search(r'QUESTIONS:\s*\[(.*?)\]', response, re.DOTALL | re.IGNORECASE)
        if q_match:
            questions = [q.strip().strip('"\'') for q in q_match.group(1).split(',') if q.strip()]
        return {"status": "need_info", "questions": questions or ["Уточните детали задачи"]}
    
    # Ищем TASK_BRIEF или берём весь ответ
    brief_match = re.search(r'TASK_BRIEF:\s*(.*?)(?=\n[A-Z]+:|$)', response, re.DOTALL | re.IGNORECASE)
    plan_text = brief_match.group(1).strip() if brief_match else response.strip()
    
    return {"status": "ok", "plan": plan_text}
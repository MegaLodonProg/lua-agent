# main.py
import os
import re
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from agents.validator import validate_lua_syntax

# Импортием агентов из папки agents
from agents import planner, coder, reviewer, fixer

app = FastAPI(title="LocalScript Agent", version="1.0")

class TaskRequest(BaseModel):
    prompt: str
    context: Optional[str] = ""

class TaskResponse(BaseModel):
    status: str  # ok, need_info, error
    code: Optional[str] = None
    plan: Optional[str] = None
    questions: Optional[List[str]] = None
    iterations: int = 0

def clean_lua_code(text: str) -> str:
    """Убирает markdown-разметку и лишний текст, оставляя только Lua код."""
    # Ищем блок кода внутри  ```lua ... ```
    match = re.search(r"```lua\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    # Если нет разметки, пытаемся отсечь пояснения (эвристика)
    # Но лучше полагаться на то, что модель вернет код, если промпт строгий
    return text.strip()

@app.post("/generate", response_model=TaskResponse)
async def generate_code_endpoint(request: TaskRequest):
    # 1. Планирование
    plan_result = planner.plan(request.prompt, request.context)
    if plan_result.get("status") == "need_info":
        return TaskResponse(status="need_info", questions=plan_result.get("questions", []))
    
    plan_text = plan_result.get("plan", "")
    
    # 2. Генерация + цикл исправлений
    code = ""
    last_review = ""  # <-- ИНИЦИАЛИЗАЦИЯ ПЕРЕД ЦИКЛОМ (фикс бага)
    max_iterations = 2
    
    for i in range(max_iterations + 1):
        # Генерация или исправление
        if i == 0:
            raw = coder.generate_code(request.prompt, plan_text)
        else:
            raw = fixer.fix(code, last_review)
        
        code = clean_lua_code(raw)
        
        # Проверка кода
        last_review = reviewer.review(code)
        
        # Если ОК или последняя итерация — возвращаем
        if "OK" in last_review.upper() or i == max_iterations:
            # Валидация синтаксиса (опционально, если есть validator)
            try:
                from agents.validator import validate_lua_syntax
                is_valid, msg = validate_lua_syntax(code)
                if not is_valid and i < max_iterations:
                    last_review = f"Syntax error: {msg}"
                    continue  # попробовать исправить
            except:
                pass  # validator нет — пропускаем
            
            return TaskResponse(status="ok", code=code, plan=plan_text, iterations=i)
    
    # Фоллбэк
    return TaskResponse(status="error", code=code, iterations=max_iterations)

@app.get("/health")
def health_check():
    return {"status": "running"}

if __name__ == "__main__":
    import uvicorn
    # Слушаем все интерфейсы для работы внутри Docker
    uvicorn.run(app, host="0.0.0.0", port=8080)

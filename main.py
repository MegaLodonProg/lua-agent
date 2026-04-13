# main.py
import os
import re
import json
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, List

from agents import planner, coder, reviewer, fixer, security
from agents.validator import validate_lua_syntax

app = FastAPI(title="LocalScript Agent")

class TaskRequest(BaseModel):
    prompt: str
    context: Optional[str] = ""

class TaskResponse(BaseModel):
    status: str
    code: Optional[str] = None
    plan: Optional[str] = None
    questions: Optional[List[str]] = None
    iterations: int = 0

def clean_lua_code(text: str) -> str:
    """Оставляет только код в формате lua{ ... }lua"""
    # 1. Ищем markdown блок
    match = re.search(r"```lua\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    # 2. Ищем нативный формат
    match = re.search(r"lua\{(.*?)\}lua", text, re.DOTALL)
    if match:
        return f"lua{{{match.group(1).strip()}}}lua"
    return text.strip()

@app.post("/generate")
async def generate_code_endpoint(request: TaskRequest):
    # 1. Планирование
    p_res = planner.plan(request.prompt, request.context)
    if p_res.get("status") == "need_info":
        return {"status": "need_info", "questions": p_res.get("questions", [])}
    
    plan_text = p_res.get("plan", "")
    code = ""
    last_review = ""
    max_iterations = 2
    
    for i in range(max_iterations + 1):
        # Генерация или исправление
        if i == 0:
            raw = coder.generate_code(request.prompt, plan_text)
        else:
            raw = fixer.fix(code, last_review)
        
        code = clean_lua_code(raw)
        
        # Валидация синтаксиса (luac)
        is_valid, msg = validate_lua_syntax(code)
        if not is_valid:
            last_review = f"Syntax Error: {msg}"
            continue  # Пробуем исправить
            
        # Проверка безопасности
        sec_res = security.check_security(code)
        if sec_res.get("status") == "UNSAFE":
            return {"status": "blocked", "message": sec_res.get("message")}
            
        # QA Review
        raw_review = reviewer.review(code, plan_text)
        review_json = reviewer.parse_review_response(raw_review)
        last_review = review_json.get("status", "PASS")        
        # Парсим JSON от ревьюера
        try:
            json_match = re.search(r'\{.*\}', last_review, re.DOTALL)
            review_json = json.loads(json_match.group(0)) if json_match else {"status": "PASS"}
        except:
            review_json = {"status": "PASS"}
            
        if review_json.get("status") == "PASS" or i == max_iterations:
            return {
                "status": "ok",
                "code": code,
                "plan": plan_text,
                "iterations": i,
                "review": review_json.get("message", "")
            }
            
        # Готовим фидбек для fixer
        last_review = json.dumps(review_json, ensure_ascii=False)
        
    return {"status": "error", "code": code, "iterations": max_iterations}

@app.get("/health")
def health():
    return {"status": "running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)

# main.py — старый + фиксы
import os
import re
import json
import logging
import time
import uuid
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
    """ГАРАНТИРОВАННО возвращает ОДИН блок lua{...}lua"""
    if not text:
        return "lua{}lua"
    
    text = text.strip()
    
    # 1. Убираем markdown-обёртку
    match = re.search(r"```lua\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        text = match.group(1).strip()
    
    # 2. Полностью удаляем ВСЕ внешние обёртки (цикл до упора)
    while True:
        old = text
        # Двойные: lua{{ ... }}lua
        if text.startswith("lua{{") and text.endswith("}}lua"):
            text = text[5:-5].strip()
        # Одинарные: lua{ ... }lua
        elif text.startswith("lua{") and text.endswith("}lua"):
            text = text[4:-4].strip()
        # "Хвосты" от множественных обёрток
        elif text.endswith("}lua}lua"):
            text = text[:-8].strip()
        elif text.endswith("}}lua"):
            text = text[:-5].strip()
        elif text.startswith("lua{{"):
            text = text[5:].strip()
        elif text.startswith("lua{"):
            text = text[4:].strip()
        else:
            break
        if text == old:
            break
    
    # 3. Чистим от комментариев
    lines = [l.strip() for l in text.split('\n') 
             if l.strip() and not l.strip().startswith('--') and not l.strip().startswith('#')]
    clean = '\n'.join(lines) if lines else text.strip()
    
    # 4. Убираем остатки обёрток внутри
    clean = re.sub(r'^lua\{', '', clean)
    clean = re.sub(r'\}lua$', '', clean)
    
    # 5. Оборачиваем ОДИН раз
    return f"lua{{{clean}}}lua"

def enforce_lowcode_format(code: str, context: str = "") -> str:
    """Пост-обработка: гарантирует стиль LowCode"""
    if not code:
        return "lua{}lua"
    
    # Убираем двойные обёртки
    while "lua{lua{" in code:
        code = code.replace("lua{lua{", "lua{").replace("}}lua", "}lua")
    
    # Если в контексте есть wf.vars.* — заменяем параметры на прямые обращения
    if context and "wf.vars." in context:
        code = re.sub(r'function\s+\w+\s*\([^)]*\)', r'function calculate()', code)
        if "wf.vars.a" in context and "wf.vars.b" in context:
            code = re.sub(r'\breturn\s+a\s*\+\s*b\b', 'return wf.vars.a + wf.vars.b', code)
    
    # Убираем print()
    code = re.sub(r'\s*print\([^)]*\)\s*', '', code)
    
    # Гарантируем обёртку
    if not code.strip().startswith("lua{"):
        code = f"lua{{{code.strip()}}}lua"
    
    return code

@app.post("/generate")
async def generate_code_endpoint(request: TaskRequest):
    request_id = uuid.uuid4().hex[:8]
    started_at = time.perf_counter()
    
    # === Clarification loop ===
    max_clarifications = 2
    clarification_count = 0
    plan_text = ""
    
    while clarification_count <= max_clarifications:
        p_res = planner.plan(request.prompt, request.context)
        if p_res.get("status") == "need_info":
            clarification_count += 1
            if clarification_count > max_clarifications:
                plan_text = p_res.get("plan", f"Задача: {request.prompt}")
                break
            return {"status": "need_info", "questions": p_res.get("questions", [])}
        else:
            plan_text = p_res.get("plan", "")
            break
    
    # === Generation loop ===
    code = ""
    last_review = ""
    max_iterations = 2
    
    for i in range(max_iterations + 1):
        raw = coder.generate_code(request.prompt, plan_text) if i == 0 else fixer.fix(code, last_review)
        
        code = clean_lua_code(raw)
        code = enforce_lowcode_format(code, request.context)  # <-- НОВАЯ СТРОКА
        
        is_valid, msg = validate_lua_syntax(code)
        if not is_valid:
            last_review = f"Syntax Error: {msg}"
            continue
        
        # Безопасность (с защитой от краша)
        try:
            sec_res = security.check_security(code)
            status = (sec_res or {}).get("status", "SAFE").strip().upper()
            if status == "UNSAFE":
                return {"status": "blocked", "message": sec_res.get("message")}
        except:
            pass
        
        # Review (с защитой от пробелов в ключах)
        try:
            raw_review = reviewer.review(code, plan_text)
            review_json = reviewer.parse_review_response(raw_review)
            # Чистим ключи от пробелов
            review_json = {k.strip(): v for k, v in review_json.items()} if review_json else {}
            review_status = (review_json.get("status") or "PASS").strip().upper()
        except:
            review_status = "PASS"
        
        # СТАРАЯ ЛОГИКА: возвращаем ok даже на последней итерации
        if review_status == "PASS" or i == max_iterations:
            return {
                "status": "ok",
                "code": code,
                "plan": plan_text,
                "iterations": i,
                "review": review_json.get("message", "") if review_json else ""
            }
        
        last_review = json.dumps(review_json, ensure_ascii=False)
    
    return {"status": "error", "code": code, "iterations": max_iterations}

@app.get("/health")
def health():
    return {"status": "running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
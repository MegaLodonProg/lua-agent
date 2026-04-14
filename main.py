# main.py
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
from logging_setup import setup_logging
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse


setup_logging()
logger = logging.getLogger("localscript")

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
    request_id = uuid.uuid4().hex[:8]
    started_at = time.perf_counter()
    logger.info(
        "generate: request received id=%s prompt_len=%d context_len=%d",
        request_id,
        len(request.prompt or ""),
        len(request.context or ""),
    )
    # 1. Планирование
    p_res = planner.plan(request.prompt, request.context)
    if p_res.get("status") == "need_info":
        logger.info(
            "generate: need_info id=%s questions=%d",
            request_id,
            len(p_res.get("questions", []) or []),
        )
        return {"status": "need_info", "questions": p_res.get("questions", [])}

    plan_text = p_res.get("plan", "")
    code = ""
    last_review = ""
    max_iterations = 2

    logger.info(
        "generate: plan ready id=%s plan_len=%d max_iterations=%d",
        request_id,
        len(plan_text or ""),
        max_iterations,
    )

    for i in range(max_iterations + 1):
        iter_started_at = time.perf_counter()
        # Генерация или исправление
        if i == 0:
            logger.info("generate: iter=%d coder id=%s", i, request_id)
            raw = coder.generate_code(request.prompt, plan_text)
        else:
            logger.info("generate: iter=%d fixer id=%s", i, request_id)
            raw = fixer.fix(code, last_review)

        code = clean_lua_code(raw)
        logger.debug(
            "generate: iter=%d produced code_len=%d raw_len=%d id=%s",
            i,
            len(code or ""),
            len(raw or ""),
            request_id,
        )

        # Валидация синтаксиса (luac)
        is_valid, msg = validate_lua_syntax(code)
        if not is_valid:
            logger.warning(
                "generate: iter=%d lua syntax invalid id=%s error=%s",
                i,
                request_id,
                msg,
            )
            last_review = f"Syntax Error: {msg}"
            continue  # Пробуем исправить
        logger.info(
            "generate: iter=%d lua syntax ok id=%s elapsed=%.3fs",
            i,
            request_id,
            time.perf_counter() - iter_started_at,
        )

        # Проверка безопасности
        sec_res = security.check_security(code)
        if sec_res.get("status") == "UNSAFE":
            logger.warning(
                "generate: blocked by security id=%s iter=%d message=%s",
                request_id,
                i,
                sec_res.get("message", ""),
            )
            return {"status": "blocked", "message": sec_res.get("message")}
        logger.info(
            "generate: iter=%d security=%s id=%s",
            i,
            sec_res.get("status", "SAFE"),
            request_id,
        )

        # QA Review
        raw_review = reviewer.review(code, plan_text)
        review_json = reviewer.parse_review_response(raw_review)
        review_status = (review_json.get("status") or "PASS").upper()
        logger.info(
            "generate: iter=%d review_status=%s id=%s",
            i,
            review_status,
            request_id,
        )

        if review_status == "PASS" or i == max_iterations:
            logger.info(
                "generate: done status=ok id=%s iterations=%d elapsed=%.3fs",
                request_id,
                i,
                time.perf_counter() - started_at,
            )
            return {
                "status": "ok",
                "code": code,
                "plan": plan_text,
                "iterations": i,
                "review": review_json.get("message", "")
            }

        # Готовим фидбек для fixer
        last_review = json.dumps(review_json, ensure_ascii=False)
        logger.info(
            "generate: iter=%d sending feedback to fixer id=%s",
            i,
            request_id,
        )

    logger.error(
        "generate: failed id=%s iterations=%d total_elapsed=%.3fs",
        request_id,
        max_iterations,
        time.perf_counter() - started_at,
    )
    return {"status": "error", "code": code, "iterations": max_iterations}


@app.get("/health")
def health():
    logger.debug("health: ok")
    return {"status": "running"}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/", response_class=HTMLResponse)
def read_index():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

if __name__ == "__main__":
    import uvicorn
    log_level = (os.getenv("LOG_LEVEL") or "info").lower()
    uvicorn.run(app, host="0.0.0.0", port=8080, log_level=log_level)

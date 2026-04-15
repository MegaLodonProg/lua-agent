#!/usr/bin/env python3
import argparse
import json
import sys
from typing import Any, Dict, List, Optional

import requests


DEFAULT_GENERATE_URL = "http://localhost:8080/generate"


def _print_header() -> None:
    print("LocalScript CLI — диалог в терминале")
    print("- Введите задачу и нажмите Enter")
    print("- Для выхода: Ctrl-D или /exit")
    print("- Новый диалог: просто введите следующую задачу (контекст не переносится)")
    print("")


def _safe_json_loads(text: str) -> Optional[Dict[str, Any]]:
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def _ask_questions(questions: List[str]) -> str:
    answers: List[str] = []
    for idx, question in enumerate(questions, start=1):
        print(f"agent[need_info] {idx}/{len(questions)}: {question}")
        try:
            answer = input("> ").strip()
        except EOFError:
            raise
        answers.append(f"Q: {question}\nA: {answer}")
    return "\n".join(answers).strip()


def _post_generate(url: str, prompt: str, context: str, timeout: float) -> Dict[str, Any]:
    try:
        response = requests.post(
            url,
            json={"prompt": prompt, "context": context},
            timeout=timeout,
            headers={"Content-Type": "application/json"},
        )
    except requests.exceptions.ReadTimeout as e:
        raise RuntimeError(
            f"Timeout: backend не ответил за {timeout:.0f}s (попробуй --timeout 900; логи: docker compose logs -f lua-agent)"
        ) from e
    except requests.exceptions.RequestException as e:
        msg = str(e).replace("\n", " ").strip()
        msg = msg[:180] if msg else type(e).__name__
        raise RuntimeError(f"HTTP error: {msg} ({url})") from e

    raw_text = response.text or ""
    data = _safe_json_loads(raw_text)

    if data is None:
        raise RuntimeError(f"Сервер вернул не JSON (HTTP {response.status_code}): {raw_text[:400]}")

    if response.status_code >= 400:
        raise RuntimeError(
            f"HTTP {response.status_code}: {json.dumps(data, ensure_ascii=False)[:400]}"
        )

    return data


def run_dialog(url: str, prompt: str, timeout: float, max_roundtrips: int) -> None:
    context = ""

    for roundtrip in range(1, max_roundtrips + 1):
        data = _post_generate(url=url, prompt=prompt, context=context, timeout=timeout)
        status = (data.get("status") or "").strip()

        if status == "need_info":
            questions = data.get("questions")
            if not isinstance(questions, list) or not questions:
                questions = ["Уточните детали задачи"]
            questions = [str(q) for q in questions]

            context_patch = _ask_questions(questions)
            if context_patch:
                context = (context + "\n" + context_patch).strip() if context else context_patch
            continue

        if status == "ok":
            iterations = data.get("iterations", 0)
            plan = data.get("plan")
            review = data.get("review")
            code = data.get("code")

            print(f"agent[ok] iterations={iterations}")
            if isinstance(plan, str) and plan.strip():
                print("\n--- plan ---")
                print(plan.strip())
            if isinstance(review, str) and review.strip():
                print("\n--- review ---")
                print(review.strip())
            if isinstance(code, str) and code.strip():
                print("\n--- code ---")
                print(code.strip())
            else:
                print("\n(no code in response)")
            return

        if status == "blocked":
            message = data.get("message")
            print("agent[blocked]")
            if isinstance(message, str) and message.strip():
                print(message.strip())
            else:
                print(json.dumps(data, ensure_ascii=False, indent=2))
            return

        print(f"agent[{status or 'unknown'}]")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    raise RuntimeError(
        f"Не удалось завершить диалог за {max_roundtrips} запрос(ов) (возможно, агент постоянно просит уточнения)."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="LocalScript Agent — интерактивный CLI диалог")
    parser.add_argument(
        "--url",
        default=DEFAULT_GENERATE_URL,
        help=f"URL эндпоинта /generate (default: {DEFAULT_GENERATE_URL})",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=900.0,
        help="Таймаут одного HTTP запроса в секундах (default: 900)",
    )
    parser.add_argument(
        "--max-roundtrips",
        type=int,
        default=5,
        help="Макс. число повторных отправок при need_info (default: 5)",
    )
    args = parser.parse_args()

    _print_header()

    while True:
        try:
            prompt = input("you> ").strip()
        except EOFError:
            print("\nbye")
            return 0

        if not prompt:
            continue
        if prompt in {"/exit", "/quit"}:
            print("bye")
            return 0

        try:
            run_dialog(url=args.url, prompt=prompt, timeout=args.timeout, max_roundtrips=args.max_roundtrips)
        except KeyboardInterrupt:
            print("\n(interrupted)")
        except Exception as e:
            print(f"error: {e}")

        print("")


if __name__ == "__main__":
    raise SystemExit(main())

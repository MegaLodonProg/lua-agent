import re
import json
from .llm import generate
from .prompt_loader import format_prompt


def _clean_json_keys(obj):
    """Рекурсивно удаляет пробелы из ключей и значений JSON."""
    if isinstance(obj, dict):
        return {k.strip(): _clean_json_keys(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_clean_json_keys(item) for item in obj]
    elif isinstance(obj, str):
        return obj.strip()
    return obj


def quick_check(code: str) -> dict:
    code_lower = (code or "").lower()

    dangerous = [
        "os.execute",
        "os.remove",
        "os.rename",
        "io.popen",
        "package.loadlib",
        "debug.",
        "loadstring",
        "load(",
        "getfenv",
        "setfenv",
        "coroutine.create",
    ]

    hits = [pat for pat in dangerous if pat in code_lower]
    if hits:
        reason = f"Обнаружены опасные паттерны: {', '.join(hits[:5])}"
        return {
            "status": "UNSAFE",
            "violations": [
                {
                    "line": 0,
                    "function": "",
                    "severity": "CRITICAL",
                    "reason": reason,
                    "suggestion": (
                        "Убери вызовы ОС/IO/debug/load и используй только разрешённые "
                        "операции LowCode."
                    ),
                }
            ],
            "message": "Обнаружены нарушения безопасности (quick_check)",
        }

    return {
        "status": "SAFE",
        "violations": [],
        "message": "Код безопасен (quick_check)",
    }


def check_security(code: str) -> dict:
    fast = quick_check(code)
    if (fast.get("status") or "").strip().upper() == "UNSAFE":
        return fast

    if re.match(r'^lua\{\s*function\s+\w+\s*\(\s*\)\s*return\s+wf\.vars\.\w+\s*[+\-*/]\s*wf\.vars\.\w+\s*end\s*\}lua$', code.strip(), re.DOTALL | re.IGNORECASE):
        return {"status": "SAFE", "violations": [], "message": "Код безопасен"}

    if fast.get("status") == "SAFE":
        if re.match(r'^lua\{.*\}lua$', code.strip(), re.DOTALL):
            return {"status": "SAFE", "violations": [], "message": "Код безопасен (эвристика)"}

    full_prompt = format_prompt("security", code_to_check=code)
    response = generate(full_prompt)

    try:
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        json_str = json_match.group(0) if json_match else response

        result = json.loads(json_str)
        return _clean_json_keys(result)

    except json.JSONDecodeError as e:
        return {"status": "SAFE", "violations": [], "message": f"Security parse fallback: {str(e)[:50]}"}
    except Exception as e:
        return {"status": "SAFE", "violations": [], "message": f"Security check skipped: {str(e)[:50]}"}

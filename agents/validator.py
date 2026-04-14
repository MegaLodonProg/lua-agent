# agents/validator.py
import subprocess
import logging


logger = logging.getLogger(__name__)


def validate_lua_syntax(code: str) -> tuple[bool, str]:
    """
    Проверяет синтаксис Lua через luac -p.
    Возвращает (is_valid: bool, message: str)
    """
    try:
        # Убираем обёртку lua{ }lua, luac принимает чистый Lua
        clean = code.replace("lua{", "").replace("}lua", "").strip()
        result = subprocess.run(
            ['luac', '-p', '-'],
            input=clean.encode('utf-8'),
            capture_output=True,
            timeout=5
        )
        if result.returncode == 0:
            return True, "OK"
        else:
            err = result.stderr.decode('utf-8', errors='ignore').strip()
            logger.info(
                "validator: luac reported syntax error err=%r",
                err[:200],
            )
            return False, err or "Syntax error"
    except FileNotFoundError:
        logger.warning(
            "validator: luac not installed; skipping syntax validation"
        )
        return True, "luac not installed (fallback to OK)"
    except Exception as e:
        logger.exception("validator: validation failed")
        return False, f"Validation failed: {str(e)}"

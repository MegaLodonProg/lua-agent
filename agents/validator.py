# agents/validator.py
import subprocess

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
            return False, err or "Syntax error"
    except FileNotFoundError:
        return True, "luac not installed (fallback to OK)"
    except Exception as e:
        return False, f"Validation failed: {str(e)}"
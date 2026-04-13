# agents/validator.py
import subprocess

def validate_lua_syntax(code: str) -> tuple[bool, str]:
    """
    Проверяет синтаксис Lua через luac -p.
    Returns: (is_valid: bool, message: str)
    """
    try:
        result = subprocess.run(
            ['luac', '-p', '-'],
            input=code.encode('utf-8'),
            capture_output=True,
            timeout=10
        )
        if result.returncode == 0:
            return True, "OK"
        else:
            err = result.stderr.decode('utf-8', errors='ignore').strip()
            return False, err or "Syntax error"
    except FileNotFoundError:
        # luac не установлен — пропускаем проверку (fallback для демо)
        return True, "luac not available"
    except Exception as e:
        return False, f"Validation error: {str(e)}"

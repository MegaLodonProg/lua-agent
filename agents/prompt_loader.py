# agents/prompt_loader.py
import os
import re
from functools import lru_cache

PROMPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'prompts'))

@lru_cache(maxsize=8)
def load_prompt(name: str) -> str:
    """Загружает .md файл и кэширует его."""
    path = os.path.join(PROMPTS_DIR, f"{name}.md")
    if not os.path.exists(path):
        return f"# ERROR: Prompt '{name}.md' not found"
    with open(path, 'r', encoding='utf-8') as f:
        return f.read().strip()

def format_prompt(name: str, **kwargs) -> str:
    """
    Безопасно подставляет переменные в промпт.
    Все неизвестные {ключи} автоматически экранируются в {{ключи}}.
    """
    template = load_prompt(name)
    
    # Список известных переменных, которые МОЖНО подставлять
    known_vars = {
        'user_input', 'clarification_history', 'task_brief',
        'code_to_check', 'sandbox_output', 'sandbox_error'
    }
    
    # 1. Сначала подставляем известные переменные
    for key in known_vars:
        if key in kwargs:
            template = template.replace(f'{{{key}}}', str(kwargs[key]))
    
    # 2. Все оставшиеся {слово} экранируем: {word} → {{word}}
    # Это защитит от KeyError для литеральных скобок в тексте
    template = re.sub(r'\{([a-zA-Z_][a-zA-Z0-9_]*)\}', r'{{\1}}', template)
    
    # 3. Убираем двойное экранирование для уже подставленных переменных
    # (если они случайно попали под замену выше)
    for key in known_vars:
        if key in kwargs:
            template = template.replace(f'{{{{{key}}}}}', str(kwargs[key]))
    
    return template
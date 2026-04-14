import os
import re
import logging
from functools import lru_cache

# Абсолютный путь к папке prompts относительно этого файла
PROMPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'prompts'))


logger = logging.getLogger(__name__)

@lru_cache(maxsize=8)
def load_prompt(name: str) -> str:
    """Загружает .md файл и кэширует его."""
    path = os.path.join(PROMPTS_DIR, f"{name}.md")
    if not os.path.exists(path):
        logger.error("prompt_loader: prompt not found name=%s path=%s", name, path)
        return f"# ERROR: Prompt '{name}.md' not found in {PROMPTS_DIR}"
    with open(path, 'r', encoding='utf-8') as f:
        logger.debug("prompt_loader: loaded prompt name=%s", name)
        return f.read().strip()

def format_prompt(name: str, **kwargs) -> str:
    """
    Безопасно подставляет переменные в промпт.
    Если какой-то {placeholder} не передан — подставит пустую строку,
    чтобы .format() не упал с KeyError.
    """
    template = load_prompt(name)
    # Находим все имена переменных в фигурных скобках
    placeholders = set(re.findall(r'\{(\w+)\}', template))
    # Заполняем отсутствующие пустыми строками
    for p in placeholders:
        kwargs.setdefault(p, "")
    return template.format(**kwargs)
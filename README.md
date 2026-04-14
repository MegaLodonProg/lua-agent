# LocalScript Agent

AI-агент для генерации Lua-кода на естественном языке. Работает полностью локально.

## 🚀 Быстрый запуск

```bash
# 1. Собрать и запустить
docker compose up -d --build

# 2. Скачать модель (один раз)
docker compose exec -it ollama ollama pull qwen2.5-coder:7b-instruct-q4_K_M

# Если в логах lua-agent видишь 404 от Ollama — почти всегда это значит,
# что модель ещё не скачана (проверь шаг 2).

# 3. Проверить работу
curl http://localhost:8080/health

# 4. Отправить задачу агенту
curl -X POST http://localhost:8080/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Напиши функцию на Lua, которая складывает два числа",
    "context": ""
  }'

# 4. Нормальный диалог в терминале (интерактивный CLI)
# Если модель тяжёлая и генерация занимает минуты — увеличь таймаут.
docker compose exec -it lua-agent python cli_chat.py --timeout 900

# 5. Посмотреть логи пайплайна (plan → code → validate → security → review → fix)
docker compose logs -f lua-agent

# 6. Включить подробные логи (DEBUG)
# Вариант A: разово
LOG_LEVEL=DEBUG docker compose up -d --build
# Вариант B: отредактировать docker-compose.yaml (LOG_LEVEL=DEBUG) и пересобрать

# 6. У нас есть веб-версия)
Зайдите на сайт http://localhost:8080

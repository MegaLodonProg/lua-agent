import os
import requests

# Читаем из env переменных (приоритет) или дефолты
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
MODEL = os.getenv("MODEL_NAME", "qwen2.5-coder:7b-instruct-q4_K_M")

def generate(prompt):
    if "ТЕСТ" in OLLAMA_URL or not OLLAMA_URL:
        return f"[TEST MODE] Generated for: {prompt[:30]}..."
    
    try:
        # Важно: увеличиваем таймаут, так как локальная генерация может быть долгой
        response = requests.post(
            OLLAMA_URL, 
            json={
                "model": MODEL,
                "prompt": prompt,
                "options": {
                    "num_ctx": 4096,
                    "num_predict": 256, # Фикс из ТЗ
                    "temperature": 0.2
                },
                "stream": False
            },
            timeout=120 
        )
        response.raise_for_status()
        return response.json()["response"]
    except Exception as e:
        return f"ERROR: LLM connection failed - {str(e)}"

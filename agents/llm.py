import requests

# ссыль на локалхост и имя нейронки
OLLAMA_URL = ""
MODEL = ""


def generate(prompt):
    if OLLAMA_URL == "":
        return f"[ТЕСТОВЫЙ РЕЖИМ] Ответ на запрос: {prompt[:50]}..."
    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "prompt": prompt,
        "options": {
            "num_ctx": 4096,
            "num_predict": 256,
            "temperature": 0.2
        },
        "stream": False
    })
    return response.json()["response"]

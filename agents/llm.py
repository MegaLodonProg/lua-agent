import os
import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama-cpu:11434/api/generate")
MODEL = os.getenv("MODEL_NAME", "qwen2.5-coder:1.5b")

def generate(prompt: str) -> str:
    if not OLLAMA_URL or "ТЕСТ" in OLLAMA_URL:
        return f"[TEST MODE] Generated for: {prompt[:50]}..."
    
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "options": {
                    "num_ctx": 4096,
                    "num_predict": 256,
                    "temperature": 0.2
                },
                "stream": False
            },
            timeout=120
        )
        response.raise_for_status()
        return response.json().get("response", "").strip()
    except Exception as e:
        return f"ERROR: LLM connection failed - {str(e)}"
import os
import logging
import time
import requests
from requests import HTTPError

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama-cpu:11434/api/generate")
MODEL = os.getenv("MODEL_NAME", "qwen2.5-coder:1.5b")


logger = logging.getLogger(__name__)


def _get_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        logger.warning(
            "Invalid %s=%r; using default %d",
            name,
            os.getenv(name),
            default,
        )
        return default


def _get_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        logger.warning(
            "Invalid %s=%r; using default %s",
            name,
            os.getenv(name),
            default,
        )
        return default


def generate(prompt: str) -> str:
    if not OLLAMA_URL or "ТЕСТ" in OLLAMA_URL:
        logger.info(
            "LLM: test mode url=%r model=%r prompt_len=%d",
            OLLAMA_URL,
            MODEL,
            len(prompt or ""),
        )
        return f"[TEST MODE] Generated for: {prompt[:50]}..."

    try:
        num_ctx = _get_int("NUM_CTX", 4096)
        num_predict = _get_int("NUM_PREDICT", 256)
        temperature = _get_float("TEMPERATURE", 0.2)
        timeout = _get_float("LLM_TIMEOUT", 120)
        started_at = time.perf_counter()
        logger.info(
            "LLM: start model=%s url=%s len=%d ctx=%d pred=%d temp=%s",
            MODEL,
            OLLAMA_URL,
            len(prompt or ""),
            num_ctx,
            num_predict,
            temperature,
        )
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "options": {
                    "num_ctx": num_ctx,
                    "num_predict": num_predict,
                    "temperature": temperature,
                },
                "stream": False,
            },
            timeout=timeout,
        )

        if response.status_code >= 400:
            body_prefix = (response.text or "")[:200].replace("\n", " ")
            logger.error(
                "LLM: http error status=%d body_prefix=%r",
                response.status_code,
                body_prefix,
            )

            if response.status_code == 404:
                return (
                    "ERROR: Ollama вернул 404. Часто это значит, что модель "
                    "ещё не скачана. Скачай модель: "
                    "docker compose exec -it ollama ollama pull "
                    f"{MODEL}"
                )

            response.raise_for_status()

        text = response.json().get("response", "").strip()
        logger.info(
            "LLM: request ok elapsed=%.3fs response_len=%d",
            time.perf_counter() - started_at,
            len(text),
        )
        return text
    except HTTPError:
        logger.exception("LLM: request failed with HTTP error")
        return "ERROR: LLM HTTP request failed"
    except Exception as e:
        logger.exception(
            "LLM: request failed model=%s url=%s",
            MODEL,
            OLLAMA_URL,
        )
        return f"ERROR: LLM connection failed - {str(e)}"

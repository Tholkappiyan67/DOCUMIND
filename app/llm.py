import httpx                        # sends HTTP requests

from app.config import LLM_MODEL, OLLAMA_URL


class LLMError(Exception):
    """The model could not answer."""


def generate(system: str, user: str) -> str:
    payload = {
        "model": LLM_MODEL,
        "messages": [{"role": "system", "content": system},   # the rules
                     {"role": "user", "content": user}],      # context + question
        "stream": False,                                      # one full reply
        "options": {"temperature": 0, "num_ctx": 4096},       # less creative
    }
    try:
        response = httpx.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=300)
        response.raise_for_status()           # turn 404/500 into an error
    except httpx.HTTPError as error:
        raise LLMError(f"Ollama failed. Is it running, and is "
                       f"{LLM_MODEL} downloaded? ({error})") from error
    return response.json()["message"]["content"].strip()
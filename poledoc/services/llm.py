import asyncio
import hashlib
import json
import logging
from typing import AsyncGenerator, Dict, List, Optional
import httpx
from poledoc.config import settings

logger = logging.getLogger("poledoc.llm")

MAX_RETRIES = 3
RETRY_BASE_DELAY = 2.0
RETRY_MAX_DELAY = 30.0


async def retry_with_backoff(func, *args, **kwargs):
    last_exception = None
    delay = RETRY_BASE_DELAY
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            last_exception = e
            if attempt < MAX_RETRIES:
                logger.warning(f"Attempt {attempt}/{MAX_RETRIES} failed: {e}. Retrying in {delay:.1f}s...")
                await asyncio.sleep(delay)
                delay = min(delay * 2, RETRY_MAX_DELAY)
    raise last_exception


def _cached_embedding_key(text: str, model: str) -> str:
    return hashlib.md5(f"{model}:{text}".encode()).hexdigest()


def _cached_structured_key(prompt: str, schema_str: str, model: str) -> str:
    return hashlib.md5(f"{model}:{prompt}:{schema_str}".encode()).hexdigest()


_embedding_cache: Dict[str, List[float]] = {}
_structured_cache: Dict[str, dict] = {}
MAX_CACHE_SIZE = 500


class LLMService:
    def __init__(self):
        self.llm_configs = []
        self.embedding_configs = []

        primary_llm = {
            "provider": settings.LLM_PROVIDER,
            "api_key": settings.LLM_API_KEY,
            "model": settings.LLM_MODEL,
            "base_url": settings.LLM_BASE_URL,
        }
        self.llm_configs.append(primary_llm)

        fb1_llm = {
            "provider": settings.FALLBACK_1_LLM_PROVIDER,
            "api_key": settings.FALLBACK_1_LLM_API_KEY,
            "model": settings.FALLBACK_1_LLM_MODEL,
            "base_url": settings.FALLBACK_1_LLM_BASE_URL,
        }
        if fb1_llm.get("api_key"):
            self.llm_configs.append(fb1_llm)

        fb2_llm = {
            "provider": settings.FALLBACK_2_LLM_PROVIDER,
            "api_key": settings.FALLBACK_2_LLM_API_KEY,
            "model": settings.FALLBACK_2_LLM_MODEL,
            "base_url": settings.FALLBACK_2_LLM_BASE_URL,
        }
        if fb2_llm.get("api_key"):
            self.llm_configs.append(fb2_llm)

        primary_emb = {
            "provider": settings.EMBEDDING_PROVIDER,
            "api_key": settings.EMBEDDING_API_KEY,
            "model": settings.EMBEDDING_MODEL,
            "base_url": settings.EMBEDDING_BASE_URL,
        }
        self.embedding_configs.append(primary_emb)

        fb1_emb = {
            "provider": settings.FALLBACK_1_EMBEDDING_PROVIDER,
            "api_key": settings.FALLBACK_1_EMBEDDING_API_KEY,
            "model": settings.FALLBACK_1_EMBEDDING_MODEL,
            "base_url": settings.FALLBACK_1_EMBEDDING_BASE_URL,
        }
        if fb1_emb.get("api_key"):
            self.embedding_configs.append(fb1_emb)

        fb2_emb = {
            "provider": settings.FALLBACK_2_EMBEDDING_PROVIDER,
            "api_key": settings.FALLBACK_2_EMBEDDING_API_KEY,
            "model": settings.FALLBACK_2_EMBEDDING_MODEL,
            "base_url": settings.FALLBACK_2_EMBEDDING_BASE_URL,
        }
        if fb2_emb.get("api_key"):
            self.embedding_configs.append(fb2_emb)

    async def generate_text(self, prompt: str, system_instruction: str = "") -> str:
        for config in self.llm_configs:
            try:
                logger.info(f"Attempting generate_text using {config['provider']} provider ({config['model']})...")
                result = await retry_with_backoff(self._call_llm_api_async, prompt, system_instruction, config)
                if result and result.strip():
                    return result
            except Exception as e:
                logger.warning(f"{config['provider']} failed: {e}")
                continue
        raise RuntimeError("All LLM providers exhausted for generate_text.")

    async def generate_text_stream(self, prompt: str, system_instruction: str = "") -> AsyncGenerator[str, None]:
        sent_first = False
        for config in self.llm_configs:
            try:
                logger.info(f"Attempting generate_text_stream using {config['provider']} provider ({config['model']})...")
                async for chunk in self._call_llm_api_stream_async(prompt, system_instruction, config):
                    sent_first = True
                    yield chunk
                if sent_first:
                    return
            except Exception as e:
                logger.warning(f"{config['provider']} streaming failed: {e}")
                continue
        if not sent_first:
            raise RuntimeError("All LLM providers exhausted for generate_text_stream.")

    async def generate_structured_output(self, prompt: str, response_schema: dict, system_instruction: str = "") -> dict:
        cache_key = _cached_structured_key(prompt, json.dumps(response_schema, sort_keys=True), "auto")
        if cache_key in _structured_cache:
            logger.info("Returning cached structured output.")
            return _structured_cache[cache_key]

        for config in self.llm_configs:
            try:
                logger.info(f"Attempting generate_structured_output using {config['provider']} provider ({config['model']})...")
                result = await retry_with_backoff(
                    self._call_llm_api_async, prompt, system_instruction, config, response_schema
                )
                if result and result.strip():
                    parsed = json.loads(result)
                    if len(_structured_cache) < MAX_CACHE_SIZE:
                        _structured_cache[cache_key] = parsed
                    return parsed
            except Exception as e:
                logger.warning(f"{config['provider']} structured output failed: {e}")
                continue
        raise RuntimeError("All LLM providers exhausted for generate_structured_output.")

    async def get_embedding(self, text: str) -> List[float]:
        cache_key = _cached_embedding_key(text, "auto")
        if cache_key in _embedding_cache:
            return _embedding_cache[cache_key]

        for config in self.embedding_configs:
            try:
                logger.info(f"Attempting embedding using {config['provider']} provider ({config['model']})...")
                vector = await retry_with_backoff(self._call_embedding_api_async, text, config)
                vector = self._adjust_dimension(vector)
                if len(_embedding_cache) < MAX_CACHE_SIZE:
                    _embedding_cache[cache_key] = vector
                return vector
            except Exception as e:
                logger.warning(f"{config['provider']} embedding failed: {e}")
                continue
        raise RuntimeError("All embedding providers exhausted.")

    async def _call_llm_api_async(
        self,
        prompt: str,
        system_instruction: str,
        config: dict,
        response_schema: Optional[dict] = None,
    ) -> str:
        headers = {
            "Authorization": f"Bearer {config['api_key']}",
            "Content-Type": "application/json",
        }

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload: dict = {
            "model": config["model"],
            "messages": messages,
            "max_tokens": 16384,
        }

        if response_schema:
            payload["response_format"] = {"type": "json_object", "schema": response_schema}

        base_url = config["base_url"].rstrip("/")

        if config["provider"] == "google" or "generativelanguage" in base_url:
            url = f"{base_url}/models/{config['model']}:generateContent?key={config['api_key']}"
            payload = {
                "system_instruction": {"parts": [{"text": system_instruction}]} if system_instruction else None,
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": 16384},
            }
            payload = {k: v for k, v in payload.items() if v is not None}
            async with httpx.AsyncClient(timeout=60.0) as client:
                res = await client.post(url, headers={"Content-Type": "application/json"}, json=payload)
                res.raise_for_status()
                data = res.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts)
                    return text
                return ""
        else:
            url = f"{base_url}/chat/completions"
            async with httpx.AsyncClient(timeout=60.0) as client:
                res = await client.post(url, headers=headers, json=payload)
                res.raise_for_status()
                data = res.json()
                return data["choices"][0]["message"]["content"]

    async def _call_llm_api_stream_async(
        self,
        prompt: str,
        system_instruction: str,
        config: dict,
    ) -> AsyncGenerator[str, None]:
        headers = {
            "Authorization": f"Bearer {config['api_key']}",
            "Content-Type": "application/json",
        }

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": config["model"],
            "messages": messages,
            "max_tokens": 16384,
            "stream": True,
        }

        base_url = config["base_url"].rstrip("/")
        url = f"{base_url}/chat/completions"

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as res:
                res.raise_for_status()
                async for line in res.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            choices = data.get("choices")
                            if isinstance(choices, list) and len(choices) > 0:
                                delta = choices[0].get("delta", {})
                                content = delta.get("content", "")
                                if not content and delta.get("reasoning"):
                                    # Handle reasoning stream tokens if content not yet available
                                    pass
                                if content:
                                    yield content
                        except Exception:
                            continue

    async def _call_embedding_api_async(self, text: str, config: dict) -> List[float]:
        headers = {
            "Authorization": f"Bearer {config['api_key']}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": config["model"],
            "input": text,
        }

        base_url = config["base_url"].rstrip("/")
        url = f"{base_url}/embeddings"

        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(url, headers=headers, json=payload)
            res.raise_for_status()
            data = res.json()
            return data["data"][0]["embedding"]

    def _adjust_dimension(self, vector: List[float], target_dim: int = 1536) -> List[float]:
        current_dim = len(vector)
        if current_dim == target_dim:
            return vector
        elif current_dim < target_dim:
            return vector + [0.0] * (target_dim - current_dim)
        else:
            return vector[:target_dim]


llm_service = LLMService()

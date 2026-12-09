"""
LLM Client Module — Unified Resilient LLM Client with Auto-Fallback, Retries, and Structured Outputs.
"""

import os
import time
import json
import logging
import asyncio
from typing import Optional, List, Dict, Any, Type, Union
from pydantic import BaseModel, Field

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

from src.memory.db import memory_db

load_dotenv(override=True)
logger = logging.getLogger(__name__)


class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class LLMResult(BaseModel):
    content: str = ""
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    parsed: Optional[Any] = None
    provider: str = ""
    model: str = ""
    latency_ms: float = 0.0
    usage: TokenUsage = Field(default_factory=TokenUsage)
    success: bool = True
    error: Optional[str] = None


class LLMClient:
    """
    Unified LLM Client providing:
    - Multi-provider fallback chain (OpenRouter -> OpenAI -> Anthropic -> DeepSeek -> Local)
    - Circuit breaker cooldown per provider
    - Exponential backoff retries
    - Native Structured Output using Pydantic schemas
    """

    def __init__(self, fallback_configs: Optional[List[Dict[str, Any]]] = None):
        self.fallback_configs = fallback_configs or self._load_fallback_configs()
        self._provider_cooldowns: Dict[str, float] = {}
        self.cooldown_duration_sec = 60.0

    def _load_fallback_configs(self) -> List[Dict[str, Any]]:
        configs = []
        primary_provider = os.getenv("LLM_PROVIDER_NAME", "OpenRouter")
        configs.append({
            "provider": primary_provider,
            "base_url": os.getenv("LLM_BASE_URL", ""),
            "api_key": os.getenv("LLM_API_KEY", ""),
            "model": os.getenv("LLM_MODEL", "openrouter/owl-alpha"),
        })

        for i in range(1, 10):
            prov = os.getenv(f"FALLBACK_{i}_PROVIDER")
            if prov:
                configs.append({
                    "provider": prov,
                    "base_url": os.getenv(f"FALLBACK_{i}_BASE_URL", ""),
                    "api_key": os.getenv(f"FALLBACK_{i}_API_KEY", ""),
                    "model": os.getenv(f"FALLBACK_{i}_MODEL", ""),
                })
        return configs

    def is_provider_cooling_down(self, provider: str) -> bool:
        if not provider:
            return False
        cd = self._provider_cooldowns.get(provider.lower())
        if cd and time.time() < cd:
            return True
        return False

    def mark_provider_failed(self, provider: str):
        if provider:
            self._provider_cooldowns[provider.lower()] = time.time() + self.cooldown_duration_sec
            logger.warning(f"[LLMClient] Provider '{provider}' marked failing. Cooldown for {self.cooldown_duration_sec}s.")

    def clear_cooldowns(self):
        self._provider_cooldowns.clear()

    def _build_langchain_chat(self, config: Dict[str, Any], timeout: float = 30.0, streaming: bool = False) -> ChatOpenAI:
        api_key = config.get("api_key") or os.getenv("LLM_API_KEY", "sk-placeholder")
        base_url = config.get("base_url") or os.getenv("LLM_BASE_URL") or None
        model = config.get("model") or os.getenv("LLM_MODEL", "gpt-4o-mini")

        return ChatOpenAI(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=config.get("temperature", 0.0),
            streaming=streaming,
            timeout=timeout,
            max_retries=1,
        )

    def _resolve_profile_config(self, profile_name: Optional[str] = None) -> Dict[str, Any]:
        from src.api.llm import get_active_profile_llm_config
        return get_active_profile_llm_config(profile_name)

    async def invoke(
        self,
        messages: List[Union[BaseMessage, Dict[str, str], str]],
        tools: Optional[List[Any]] = None,
        response_model: Optional[Type[BaseModel]] = None,
        profile_name: Optional[str] = None,
        max_retries: int = 3,
        timeout: Optional[float] = None,
    ) -> LLMResult:
        """
        Asynchronously invoke LLM with automatic retry backoff and fallback chain.
        """
        # Normalize input messages
        formatted_messages: List[BaseMessage] = []
        for m in messages:
            if isinstance(m, BaseMessage):
                formatted_messages.append(m)
            elif isinstance(m, dict):
                role = m.get("role", "user")
                content = m.get("content", "")
                if role == "system":
                    formatted_messages.append(SystemMessage(content=content))
                elif role == "assistant":
                    formatted_messages.append(AIMessage(content=content))
                else:
                    formatted_messages.append(HumanMessage(content=content))
            elif isinstance(m, str):
                formatted_messages.append(HumanMessage(content=m))

        if profile_name:
            active_cfg = self._resolve_profile_config(profile_name)
            candidate_configs = [active_cfg] + [c for c in self.fallback_configs if c != active_cfg]
        else:
            candidate_configs = self.fallback_configs

        last_error = None

        for cfg_index, config in enumerate(candidate_configs):
            provider_name = config.get("provider", f"provider_{cfg_index}")
            if self.is_provider_cooling_down(provider_name):
                logger.info(f"[LLMClient] Skipping cooled-down provider '{provider_name}'.")
                continue

            effective_timeout = timeout or float(config.get("llm_timeout", 30))

            for attempt in range(max_retries):
                start_time = time.time()
                try:
                    chat = self._build_langchain_chat(config, timeout=effective_timeout)

                    if response_model:
                        # Native structured output
                        structured_llm = chat.with_structured_output(response_model)
                        parsed_res = await structured_llm.ainvoke(formatted_messages)
                        latency = (time.time() - start_time) * 1000

                        return LLMResult(
                            content=json.dumps(parsed_res.model_dump() if hasattr(parsed_res, "model_dump") else parsed_res, ensure_ascii=False),
                            parsed=parsed_res,
                            provider=provider_name,
                            model=config.get("model", ""),
                            latency_ms=latency,
                            success=True,
                        )

                    if tools:
                        chat_with_tools = chat.bind_tools(tools)
                        ai_msg = await chat_with_tools.ainvoke(formatted_messages)
                    else:
                        ai_msg = await chat.ainvoke(formatted_messages)

                    latency = (time.time() - start_time) * 1000

                    # Extract tool calls if any
                    tool_calls = []
                    if hasattr(ai_msg, "tool_calls") and ai_msg.tool_calls:
                        tool_calls = [
                            {"name": tc.get("name"), "args": tc.get("args", {}), "id": tc.get("id")}
                            for tc in ai_msg.tool_calls
                        ]

                    return LLMResult(
                        content=str(ai_msg.content or ""),
                        tool_calls=tool_calls,
                        provider=provider_name,
                        model=config.get("model", ""),
                        latency_ms=latency,
                        success=True,
                    )

                except Exception as e:
                    last_error = e
                    logger.warning(
                        f"[LLMClient] Attempt {attempt + 1}/{max_retries} failed on provider '{provider_name}' ({config.get('model')}): {e}"
                    )
                    if attempt < max_retries - 1:
                        await asyncio.sleep(2 ** attempt)

            # If all retries failed for this provider, mark cooldown and try next fallback
            self.mark_provider_failed(provider_name)

        return LLMResult(
            content="",
            provider="",
            model="",
            success=False,
            error=str(last_error) if last_error else "All LLM providers failed or in cooldown.",
        )

    def invoke_sync(
        self,
        messages: List[Union[BaseMessage, Dict[str, str], str]],
        tools: Optional[List[Any]] = None,
        response_model: Optional[Type[BaseModel]] = None,
        profile_name: Optional[str] = None,
        max_retries: int = 2,
        timeout: Optional[float] = None,
    ) -> LLMResult:
        """Synchronous wrapper for invoke."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import nest_asyncio
                nest_asyncio.apply()
                return loop.run_until_complete(
                    self.invoke(messages, tools, response_model, profile_name, max_retries, timeout)
                )
            return loop.run_until_complete(
                self.invoke(messages, tools, response_model, profile_name, max_retries, timeout)
            )
        except Exception:
            new_loop = asyncio.new_event_loop()
            try:
                return new_loop.run_until_complete(
                    self.invoke(messages, tools, response_model, profile_name, max_retries, timeout)
                )
            finally:
                new_loop.close()


# Singleton instance for system-wide access
llm_client = LLMClient()

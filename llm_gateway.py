"""
llm_gateway.py - Resilient Multi-Provider LLM Gateway
Primary: Groq (Ultra-fast, low token footprint, tool calling, Whisper Turbo)
Fallback 1: OpenRouter (Free tier models like Nemotron Lightning / Super)
Fallback 2: Gemini Direct
"""

import os
import json
import logging
from typing import List, Dict, Any, Optional, Union
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


class LLMGateway:
    """
    Intelligent LLM router and dispatcher.
    - Selects low-token models for fast tool dispatching and command routing.
    - Selects high-capacity reasoning models for complex planning.
    - Automatically falls back to secondary providers if rate limits or network issues occur.
    """

    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")

        import httpx
        client_timeout = httpx.Timeout(10.0, connect=4.0)

        # Clients
        self.groq_client = None
        if self.groq_api_key:
            self.groq_client = OpenAI(
                api_key=self.groq_api_key,
                base_url="https://api.groq.com/openai/v1",
                timeout=client_timeout,
                max_retries=1
            )

        self.openrouter_client = None
        if self.openrouter_api_key:
            self.openrouter_client = OpenAI(
                api_key=self.openrouter_api_key,
                base_url="https://openrouter.ai/api/v1",
                timeout=client_timeout,
                max_retries=1
            )

        # Model Definitions
        # Fast & low-token: for quick intent classification & tool calling
        self.groq_fast_model = "openai/gpt-oss-20b"
        # Reasoning & planning: for complex multi-step state graph planning
        self.groq_reasoning_model = "openai/gpt-oss-120b"
        self.groq_whisper_model = "whisper-large-v3-turbo"

        # OpenRouter free fallback models
        self.openrouter_fast_model = "nvidia/nemotron-3.5-lightning:free"
        self.openrouter_reasoning_model = "nvidia/nemotron-3-super-120b-a12b:free"

    def chat(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = "auto",
        model_type: str = "fast",
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        Executes a chat completion with automatic provider failover.
        Returns a dict:
        {
            "content": str,
            "tool_calls": list or None,
            "provider": "groq" | "openrouter" | "gemini",
            "model": str
        }
        """
        # 1. Try Primary: Groq
        if self.groq_client:
            model = self.groq_reasoning_model if model_type == "reasoning" else self.groq_fast_model
            try:
                kwargs = {
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "timeout": 12
                }
                if tools:
                    kwargs["tools"] = tools
                    kwargs["tool_choice"] = tool_choice

                response = self.groq_client.chat.completions.create(**kwargs)
                msg = response.choices[0].message
                return {
                    "content": msg.content or "",
                    "tool_calls": msg.tool_calls,
                    "provider": "groq",
                    "model": model
                }
            except Exception as e:
                logging.warning(f"[LLMGateway] Groq ({model}) failed or rate-limited: {e}. Trying fallback...")

        # 2. Try Fallback 1: OpenRouter
        if self.openrouter_client:
            model = self.openrouter_reasoning_model if model_type == "reasoning" else self.openrouter_fast_model
            try:
                kwargs = {
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "timeout": 12,
                    "extra_headers": {
                        "HTTP-Referer": "https://github.com/Lakshya/voice-ai",
                        "X-Title": "Cosmo Assistant"
                    }
                }
                if tools:
                    kwargs["tools"] = tools
                    kwargs["tool_choice"] = tool_choice

                response = self.openrouter_client.chat.completions.create(**kwargs)
                msg = response.choices[0].message
                return {
                    "content": msg.content or "",
                    "tool_calls": msg.tool_calls,
                    "provider": "openrouter",
                    "model": model
                }
            except Exception as e:
                logging.warning(f"[LLMGateway] OpenRouter ({model}) failed: {e}. Trying Gemini...")

        # 3. Fallback 2: Gemini Direct
        try:
            from gemini_module import deep_thought
            # Extract last user message
            user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
            result = deep_thought(user_msg)
            return {
                "content": result,
                "tool_calls": None,
                "provider": "gemini",
                "model": "gemini-2.5-flash"
            }
        except Exception as e:
            logging.error(f"[LLMGateway] All LLM providers failed: {e}")
            return {
                "content": "Sorry, I am having trouble connecting to all LLM providers right now.",
                "tool_calls": None,
                "provider": "error",
                "model": "none"
            }

    def transcribe_audio(self, audio_source: Union[str, Any]) -> str:
        """
        Transcribes audio using Groq Whisper Large v3 Turbo in < 250ms.
        Supports file path or open binary buffer.
        """
        if not self.groq_client:
            return ""

        whisper_prompt = "Cosmo, Pro mode, Agent mode, Study mode, YouTube, Chrome, Spotify, GitHub, search, play, open, pause, exit."
        try:
            if isinstance(audio_source, str):
                with open(audio_source, "rb") as f:
                    transcription = self.groq_client.audio.transcriptions.create(
                        model=self.groq_whisper_model,
                        file=f,
                        prompt=whisper_prompt,
                        language="en"
                    )
            else:
                transcription = self.groq_client.audio.transcriptions.create(
                    model=self.groq_whisper_model,
                    file=audio_source,
                    prompt=whisper_prompt,
                    language="en"
                )
            return transcription.text.strip()
        except Exception as e:
            logging.error(f"[LLMGateway] Audio transcription error: {e}")
            return ""


# Singleton Gateway
gateway = LLMGateway()

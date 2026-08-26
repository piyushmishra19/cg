from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.ai.config import PRODUCTION_LLM_NAMES, ai_settings
from app.ai.errors import AIProviderError
from app.ai.prompts import SYSTEM_SAFETY
from app.ai.safety import ADVISORY_NOTICE, sanitize_generated_text


@runtime_checkable
class LLMProvider(Protocol):
    name: str
    model: str

    def generate(self, prompt: str, *, system: str | None = None) -> str:
        ...


class MockLLMProvider:
    name = "mock"

    def __init__(self, model: str | None = None):
        self.model = model or ai_settings().AI_MODEL

    def generate(self, prompt: str, *, system: str | None = None) -> str:
        context_block = ""
        if "Retrieved context:" in prompt:
            context_block = prompt.split("Retrieved context:", 1)[1]
        lines = [line.strip() for line in context_block.splitlines() if line.strip()]
        excerpts = [line for line in lines if not line.startswith("[") or "]" in line][:6]
        if not excerpts:
            return (
                "Insufficient evidence is available in the supplied documents. "
                "No unsupported clinical or coverage claim can be made. "
                + ADVISORY_NOTICE
            )
        bullets = " ".join(excerpts[:4])
        response = (
            "Based only on the retrieved CareGate demo documents: "
            f"{bullets} "
            "This is an evidence summary for human review, not a diagnosis or coverage decision."
        )
        if system:
            response = f"{response} {ADVISORY_NOTICE}"
        return sanitize_generated_text(response)


class OpenAICompatibleProvider:
    name = "openai"

    def __init__(self, api_key: str, model: str, base_url: str, timeout: float = 45.0):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def generate(self, prompt: str, *, system: str | None = None) -> str:
        import httpx

        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "temperature": 0.1,
                    "messages": [
                        {"role": "system", "content": system or SYSTEM_SAFETY},
                        {"role": "user", "content": prompt},
                    ],
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            text = payload["choices"][0]["message"]["content"]
        except httpx.TimeoutException as exc:
            raise AIProviderError("The AI provider timed out. Try again or use the mock provider.") from exc
        except httpx.HTTPStatusError as exc:
            raise AIProviderError("The AI provider rejected the request. Check the model name and API key.") from exc
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise AIProviderError("The AI provider returned an unexpected response.") from exc
        except httpx.HTTPError as exc:
            raise AIProviderError("The AI provider could not be reached.") from exc
        return sanitize_generated_text(text or "")


def get_llm_provider() -> LLMProvider:
    settings = ai_settings()
    provider = settings.AI_PROVIDER.lower().strip()
    if provider in PRODUCTION_LLM_NAMES and settings.AI_API_KEY:
        return OpenAICompatibleProvider(
            api_key=settings.AI_API_KEY,
            model=settings.AI_MODEL,
            base_url=settings.AI_API_BASE_URL,
            timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
        )
    return MockLLMProvider()

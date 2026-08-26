from app.core.config import get_settings

PRODUCTION_LLM_NAMES = {"openai", "openai-compatible"}


def ai_settings():
    return get_settings()


def active_llm_name() -> str:
    settings = get_settings()
    provider = settings.AI_PROVIDER.lower().strip()
    if provider in PRODUCTION_LLM_NAMES and settings.AI_API_KEY:
        return "openai"
    return "mock"


def active_embedding_name() -> str:
    settings = get_settings()
    if settings.AI_EMBEDDING_PROVIDER.lower() == "openai" and settings.AI_API_KEY:
        return "openai"
    return "deterministic"

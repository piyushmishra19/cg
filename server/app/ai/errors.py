class AIProviderError(RuntimeError):
    """Raised when a configured production LLM/embedding call fails. Never includes secrets."""

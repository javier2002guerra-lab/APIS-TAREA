class LLMConfigurationError(Exception):
    """Raised when LLM provider config is missing or invalid."""


class LLMInvocationError(Exception):
    """Raised when an LLM call fails."""


class ResponseContractError(Exception):
    """Raised when model output cannot be repaired to match the contract."""

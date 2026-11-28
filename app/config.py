"""Runtime settings, read from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    # Any model string PydanticAI understands, e.g. "openai:gpt-4o-mini",
    # "anthropic:claude-3-5-haiku-latest" or "google-gla:gemini-1.5-flash".
    model: str = os.getenv("DOC_EXTRACTOR_MODEL", "openai:gpt-4o-mini")
    max_upload_bytes: int = int(os.getenv("DOC_EXTRACTOR_MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))


settings = Settings()

"""Anthropic API wrapper with caching, retry, and cost tracking."""

import hashlib
import logging
import sqlite3
import time
from datetime import datetime

import anthropic

from config.settings import ANTHROPIC_API_KEY, CLAUDE_MAX_TOKENS
from storage.database import get_connection, init_db

logger = logging.getLogger(__name__)

# Approximate pricing per 1M tokens (as of 2025)
TOKEN_COSTS = {
    "claude-opus-4-6": {"input": 15.0, "output": 75.0},
    "claude-sonnet-4-5-20250929": {"input": 3.0, "output": 15.0},
}


class ClaudeClient:
    """Wrapper around Anthropic's Claude API with caching and retry."""

    def __init__(self, model: str = "claude-sonnet-4-5-20250929"):
        self.model = model
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    def _content_hash(self, prompt: str, system: str) -> str:
        """Generate hash of prompt + system for cache lookup."""
        combined = f"{self.model}:{system}:{prompt}"
        return hashlib.sha256(combined.encode()).hexdigest()[:32]

    def _check_cache(self, content_type: str, content_hash: str) -> str | None:
        """Check if we have a cached analysis result."""
        conn = get_connection()
        try:
            row = conn.execute(
                """SELECT analysis FROM analysis_cache
                   WHERE content_type = ? AND content_hash = ?
                   AND created_at >= datetime('now', '-24 hours')""",
                (content_type, content_hash),
            ).fetchone()
            return row["analysis"] if row else None
        finally:
            conn.close()

    def _store_cache(self, content_type: str, content_hash: str, analysis: str, tokens: int) -> None:
        """Store analysis result in cache."""
        conn = get_connection()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO analysis_cache
                   (content_type, content_hash, analysis, model_used, tokens_used)
                   VALUES (?, ?, ?, ?, ?)""",
                (content_type, content_hash, analysis, self.model, tokens),
            )
            conn.commit()
        except sqlite3.Error:
            logger.exception("Failed to cache analysis")
        finally:
            conn.close()

    def analyze(
        self,
        prompt: str,
        system: str = "You are a senior healthcare industry analyst.",
        content_type: str = "analysis",
        use_cache: bool = True,
        max_tokens: int | None = None,
    ) -> str:
        """Send a prompt to Claude and return the response text.

        Args:
            prompt: The user message to send.
            system: System prompt for context.
            content_type: Label for caching (e.g. "daily_brief").
            use_cache: Whether to check/store in analysis_cache.
            max_tokens: Override default max tokens.

        Returns:
            The assistant's text response.
        """
        init_db()

        content_hash = self._content_hash(prompt, system)

        # Check cache first
        if use_cache:
            cached = self._check_cache(content_type, content_hash)
            if cached:
                logger.info("Cache hit for %s", content_type)
                return cached

        # Make API call with retry
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=max_tokens or CLAUDE_MAX_TOKENS,
                    system=system,
                    messages=[{"role": "user", "content": prompt}],
                )

                text = response.content[0].text
                input_tokens = response.usage.input_tokens
                output_tokens = response.usage.output_tokens
                total_tokens = input_tokens + output_tokens

                self.total_input_tokens += input_tokens
                self.total_output_tokens += output_tokens

                logger.info(
                    "Claude %s: %d input + %d output tokens",
                    self.model, input_tokens, output_tokens,
                )

                # Cache the result
                if use_cache:
                    self._store_cache(content_type, content_hash, text, total_tokens)

                return text

            except anthropic.RateLimitError:
                wait = 2 ** attempt * 5
                logger.warning("Rate limited. Waiting %ds (attempt %d/%d)", wait, attempt + 1, max_retries)
                time.sleep(wait)
            except anthropic.APIError:
                if attempt < max_retries - 1:
                    logger.exception("API error, retrying (attempt %d/%d)", attempt + 1, max_retries)
                    time.sleep(2)
                else:
                    raise

        return ""

    def estimate_cost(self) -> float:
        """Estimate total API cost for this session."""
        costs = TOKEN_COSTS.get(self.model, TOKEN_COSTS["claude-sonnet-4-5-20250929"])
        input_cost = (self.total_input_tokens / 1_000_000) * costs["input"]
        output_cost = (self.total_output_tokens / 1_000_000) * costs["output"]
        return round(input_cost + output_cost, 4)

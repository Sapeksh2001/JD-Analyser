"""
AI Client — Unified wrapper for multiple AI providers.
Supports Groq, OpenAI, Gemini, and OpenRouter via OpenAI-compatible API.
"""
import time
from openai import OpenAI

# Provider configurations
PROVIDER_CONFIG = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "rate_delay": 2,  # Groq is fast, 2s is enough
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "rate_delay": 1,
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "rate_delay": 2,
    },
}

# Retry config
MAX_RETRIES = 2
INITIAL_RETRY_DELAY = 10


class AIClient:
    """Unified AI client that works with multiple providers."""

    def __init__(self, provider, api_key, model):
        self.provider = provider
        self.model = model
        self.rate_delay = PROVIDER_CONFIG.get(provider, {}).get("rate_delay", 2)

        if provider == "gemini":
            # Use native Gemini SDK
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            self._gemini_model = genai.GenerativeModel(model)
            self._client = None
        else:
            # Use OpenAI-compatible client
            base_url = PROVIDER_CONFIG[provider]["base_url"]
            self._client = OpenAI(api_key=api_key, base_url=base_url)
            self._gemini_model = None

    def generate(self, prompt, max_retries=MAX_RETRIES):
        """Generate text from a prompt with retry logic."""
        for attempt in range(max_retries + 1):
            try:
                if self.provider == "gemini":
                    response = self._gemini_model.generate_content(prompt)
                    return response.text
                else:
                    response = self._client.chat.completions.create(
                        model=self.model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.7,
                        max_tokens=8000,
                    )
                    return response.choices[0].message.content

            except Exception as e:
                error_str = str(e)
                is_rate_limit = any(kw in error_str.lower() for kw in [
                    "429", "quota", "rate", "limit", "too many"
                ])

                if is_rate_limit and attempt < max_retries:
                    wait_time = INITIAL_RETRY_DELAY * (2 ** attempt)
                    print(f"[AI] Rate limited ({self.provider}), waiting {wait_time}s (attempt {attempt + 1}/{max_retries})...")
                    time.sleep(wait_time)
                else:
                    raise

    def delay(self):
        """Wait between API calls to respect rate limits."""
        time.sleep(self.rate_delay)

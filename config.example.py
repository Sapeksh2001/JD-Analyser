# ─────────────────────────────────────────────
# JD Analyser — Configuration (Template)
# ─────────────────────────────────────────────

# Select which AI provider you want to use.
# Options: "groq", "openai", "gemini", "openrouter"
# Recommendation: "groq" (Fastest, free Llama 3.3 70B, high rate limits)
AI_PROVIDER = "groq"

# Map exactly which model each provider uses
MODELS = {
    "groq": "llama-3.3-70b-versatile",
    "openai": "gpt-4o-mini",
    "gemini": "gemini-2.0-flash",           
    "openrouter": "google/gemini-2.5-flash"  
}

# ─────────────────────────────────────────────
# API KEYS
# ─────────────────────────────────────────────
# Keep this file SECURE and do not commit to public repositories.

# 1. Groq (Get key at: https://console.groq.com/keys)
GROQ_API_KEY = "gsk_..."

# 2. OpenAI (Get key at: https://platform.openai.com/api-keys)
OPENAI_API_KEY = "sk-..."

# 3. Gemini (Get key at: https://aistudio.google.com/apikey)
GEMINI_API_KEY = "AIza..."

# 4. OpenRouter (Get key at: https://openrouter.ai/keys)
OPENROUTER_API_KEY = "sk-or-v1-..."

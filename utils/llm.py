import os
import httpx

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openrouter")
LLM_API_KEY = os.getenv("LLM_API_KEY")
OPENROUTER_BASE = os.getenv("OPENROUTER_BASE", "https://openrouter.ai/api/v1")
OPENAI_BASE = os.getenv("OPENAI_BASE", "https://api.openai.com/v1")

async def query_llm(messages: list) -> str:
    """
    Send the chat messages to your LLM provider (OpenRouter or OpenAI) and return the answer string.
    """
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "gpt-4o-mini",
        "messages": messages
    }

    async with httpx.AsyncClient() as client:
        if LLM_PROVIDER == "openrouter":
            url = f"{OPENROUTER_BASE}/chat/completions"
        elif LLM_PROVIDER == "openai":
            url = f"{OPENAI_BASE}/chat/completions"
        else:
            # fallback
            return "LLM provider not supported."

        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()

        # Extract the text from response, adapt if needed
        return data["choices"][0]["message"]["content"]

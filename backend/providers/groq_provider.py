from typing import Any, Dict, List, Optional
from groq import AsyncGroq
from providers.base_provider import BaseProvider


class GroqProvider(BaseProvider):
    def __init__(self, api_key: str, model_name: str = "llama-3.3-70b-versatile", base_url: Optional[str] = None):
        self.client = AsyncGroq(
            api_key=api_key,
            base_url=base_url if base_url else "https://api.groq.com",
        )
        self.model_name = model_name or "llama-3.3-70b-versatile"

    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
        )
        return response.choices[0].message.content or ""

    async def generate_image(self, prompt: str, aspect_ratio: str = "16:9") -> str:
        raise NotImplementedError("Groq does not support image generation.")

    async def verify_connection(self) -> Dict[str, Any]:
        try:
            if not self.client.api_key:
                return {"status": "error", "message": "Groq API Key is missing"}
            await self.client.models.list()
            return {"status": "success", "message": "Connected to Groq"}
        except Exception as e:
            return {"status": "error", "message": f"Groq Error: {str(e)}"}

    async def list_models(self) -> List[Dict[str, Any]]:
        try:
            models = await self.client.models.list()
            return [{"id": m.id, "name": m.id} for m in models.data]
        except Exception:
            return [
                {"id": "llama-3.3-70b-versatile", "name": "Llama 3.3 70B Versatile"},
                {"id": "llama-3.1-8b-instant", "name": "Llama 3.1 8B Instant"},
            ]

    def get_name(self) -> str:
        return f"Groq ({self.model_name})"

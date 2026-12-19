from typing import Any, Dict, List, Optional
import anthropic
from providers.base_provider import BaseProvider


class AnthropicProvider(BaseProvider):
    def __init__(self, api_key: str, model_name: str = "claude-sonnet-4-20250514", base_url: Optional[str] = None):
        self.client = anthropic.AsyncAnthropic(
            api_key=api_key,
            base_url=base_url if base_url else "https://api.anthropic.com",
        )
        self.model_name = model_name or "claude-sonnet-4-20250514"

    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        kwargs: Dict[str, Any] = {
            "model": self.model_name,
            "max_tokens": 2000,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            kwargs["system"] = system_prompt
        response = await self.client.messages.create(**kwargs)
        return response.content[0].text if response.content else ""

    async def generate_image(self, prompt: str, aspect_ratio: str = "16:9") -> str:
        raise NotImplementedError("Anthropic does not support native image generation.")

    async def verify_connection(self) -> Dict[str, Any]:
        try:
            if not self.client.api_key:
                return {"status": "error", "message": "Anthropic API Key is missing"}
            await self.client.messages.create(
                model=self.model_name or "claude-3-5-haiku-latest",
                max_tokens=1,
                messages=[{"role": "user", "content": "ping"}],
            )
            return {"status": "success", "message": "Connected to Anthropic"}
        except anthropic.AuthenticationError:
            return {"status": "error", "message": "Anthropic Authentication Error: Invalid API key"}
        except Exception as e:
            return {"status": "error", "message": f"Anthropic Error: {str(e)}"}

    async def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4"},
            {"id": "claude-opus-4-20250514", "name": "Claude Opus 4"},
            {"id": "claude-3-7-sonnet-latest", "name": "Claude 3.7 Sonnet (Latest)"},
            {"id": "claude-3-5-haiku-latest", "name": "Claude 3.5 Haiku (Latest)"},
        ]

    def get_name(self) -> str:
        return f"Anthropic ({self.model_name})"

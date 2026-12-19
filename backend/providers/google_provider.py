import asyncio
import base64
import logging
from typing import Any, Dict, List, Optional

from google import genai  # type: ignore
from google.genai import types  # type: ignore
from providers.base_provider import BaseProvider, ImageGenerationError  # type: ignore

logger = logging.getLogger("storyboard-api")


class GoogleProvider(BaseProvider):
    def __init__(self, api_key: str, model_name: str = "gemini-2.5-flash"):
        self.api_key = api_key
        self.model_name = model_name or "gemini-2.5-flash"
        self.client = genai.Client(api_key=api_key)

    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        try:
            full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
            aio_models = getattr(getattr(self.client, "aio", None), "models", None)
            if aio_models is not None and hasattr(aio_models, "generate_content"):
                response = await aio_models.generate_content(
                    model=self.model_name,
                    contents=[full_prompt],
                )
            else:
                response = await asyncio.to_thread(
                    self.client.models.generate_content,
                    model=self.model_name,
                    contents=[full_prompt],
                )
            return response.text or ""
        except Exception as e:
            logger.error("Google AI Generation Error: %s", e)
            raise e

    async def generate_image(self, prompt: str, aspect_ratio: str = "16:9") -> dict:  # type: ignore
        """Tries multiple Google image models in sequence without blocking the event loop."""
        models_to_try = [
            ("gemini-3.1-flash-image-preview", "Nano Banana 2 Preview"),
            ("gemini-3-pro-image-preview", "Nano Banana Pro Preview"),
            ("gemini-2.5-flash-preview-image-generation", "Nano Banana"),
            ("imagen-3.0-generate-002", "Imagen 3"),
            ("imagen-3.0-fast-generate-001", "Imagen 3 Fast"),
        ]

        attempts: List[Dict[str, Any]] = []

        for model_id, display_name in models_to_try:
            try:
                logger.info("Google: Trying image model %s (%s)", display_name, model_id)
                if model_id.startswith("imagen"):
                    result = await asyncio.to_thread(self._generate_with_imagen, model_id, prompt)
                else:
                    result = await asyncio.to_thread(self._generate_with_gemini_image, model_id, prompt)

                if result:
                    attempts.append({"model": display_name, "status": "success"})
                    return {
                        "image_url": result,
                        "model_used": display_name,
                        "provider": "Google AI",
                        "attempts": attempts,
                    }
                attempts.append({
                    "model": display_name,
                    "status": "failed",
                    "reason": "Model returned no image data",
                })
            except Exception as e:
                error_str = str(e)
                lower_err = error_str.lower()
                if "not found" in lower_err:
                    reason = f"{display_name} not available in your region/tier"
                elif "403" in error_str or "permission" in lower_err:
                    reason = f"Access denied for {display_name}"
                elif "safety" in lower_err or "blocked" in lower_err:
                    reason = f"Content filtered by {display_name}"
                else:
                    reason = error_str[:120]

                attempts.append({"model": display_name, "status": "failed", "reason": reason})
                logger.warning("Google: %s failed: %s", display_name, reason)
                continue

        raise ImageGenerationError("No Google image models available", attempts)

    def _generate_with_gemini_image(self, model_id: str, prompt: str) -> Optional[str]:
        """Generate image using Gemini Nano Banana models (generate_content with image output)."""
        response = self.client.models.generate_content(
            model=model_id,
            contents=[prompt],
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            ),
        )
        for part in response.candidates[0].content.parts:  # type: ignore
            if part.inline_data is not None:
                mime_type = part.inline_data.mime_type or "image/png"
                image_bytes = part.inline_data.data
                b64 = base64.b64encode(image_bytes).decode("utf-8")
                return f"data:{mime_type};base64,{b64}"
        return None

    def _generate_with_imagen(self, model_id: str, prompt: str) -> Optional[str]:
        """Generate image using Imagen models."""
        response = self.client.models.generate_images(  # type: ignore
            model=model_id,
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
            ),
        )
        if response.generated_images:  # type: ignore
            image = response.generated_images[0]  # type: ignore
            image_bytes = image.image.image_bytes  # type: ignore
            b64 = base64.b64encode(image_bytes).decode("utf-8")
            return f"data:image/png;base64,{b64}"
        return None

    async def verify_connection(self) -> Dict[str, Any]:
        try:
            await asyncio.to_thread(lambda: list(self.client.models.list()))
            return {"status": "success", "message": "Connected to Google AI"}
        except Exception as e:
            return {"status": "error", "message": f"Google AI Error: {str(e)}"}

    async def list_models(self) -> List[Dict[str, Any]]:
        try:
            raw_models = await asyncio.to_thread(lambda: list(self.client.models.list()))
            models_list = []
            for model in raw_models:
                model_id = model.name if hasattr(model, "name") else str(model)
                display = model.display_name if hasattr(model, "display_name") else model_id
                models_list.append({"id": model_id, "name": display})
            models_list.sort(key=lambda x: ("gemini" not in x["id"].lower(), x["id"]))
            return models_list
        except Exception as e:
            logger.error("Google: Failed to list models: %s", e)
            return [
                {"id": "gemini-2.5-flash", "name": "Gemini 2.5 Flash"},
                {"id": "gemini-2.5-pro", "name": "Gemini 2.5 Pro"},
            ]

    def get_name(self) -> str:
        return f"Google ({self.model_name})"

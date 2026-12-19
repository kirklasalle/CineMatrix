from providers.base_provider import BaseProvider, ImageGenerationError  # type: ignore
from typing import Any, Dict, List, Optional, Tuple
import openai  # type: ignore


class OpenAIProvider(BaseProvider):
    def __init__(self, api_key: str, base_url: Optional[str] = None, model_name: Optional[str] = None):
        self.client = openai.AsyncOpenAI(
            api_key=api_key,
            base_url=base_url if base_url else "https://api.openai.com/v1",
        )
        self.model_name = model_name or "gpt-4o"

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

    async def generate_image(self, prompt: str, aspect_ratio: str = "16:9") -> dict:  # type: ignore
        """
        Generate a storyboard image using OpenAI image models in preference order.
        Handles parameter and payload differences between gpt-image-1 (b64_json,
        1536x1024, quality='medium') and legacy DALL-E models (url, 1792x1024).
        """
        gpt_image_size_map = {
            "16:9": "1536x1024",
            "9:16": "1024x1536",
            "1:1": "1024x1024",
        }
        dalle3_size_map = {
            "16:9": "1792x1024",
            "9:16": "1024x1792",
            "1:1": "1024x1024",
        }

        models_to_try = ["gpt-image-1", "dall-e-3", "dall-e-2"]
        attempts: List[Dict[str, Any]] = []

        for model in models_to_try:
            try:
                if model == "gpt-image-1":
                    response = await self.client.images.generate(
                        model=model,
                        prompt=prompt,
                        size=gpt_image_size_map.get(aspect_ratio, "1536x1024"),
                        quality="medium",
                        n=1,
                    )
                elif model == "dall-e-3":
                    response = await self.client.images.generate(
                        model=model,
                        prompt=prompt,
                        size=dalle3_size_map.get(aspect_ratio, "1792x1024"),
                        quality="standard",
                        n=1,
                    )
                else:
                    response = await self.client.images.generate(
                        model=model,
                        prompt=prompt,
                        size="1024x1024",
                        n=1,
                    )

                item = response.data[0]  # type: ignore
                image_url = getattr(item, "url", None)
                if not image_url and getattr(item, "b64_json", None):
                    image_url = f"data:image/png;base64,{item.b64_json}"

                if not image_url:
                    attempts.append({"model": model, "status": "failed", "reason": "Empty image response"})
                    continue

                attempts.append({"model": model, "status": "success"})
                return {
                    "image_url": image_url,
                    "model_used": model,
                    "provider": "OpenAI",
                    "attempts": attempts,
                }
            except Exception as e:
                error_str = str(e)
                lower_err = error_str.lower()
                if "does not have access" in lower_err:
                    reason = f"Project does not have access to {model}"
                elif "403" in error_str:
                    reason = f"Access denied for {model}"
                elif "model_not_found" in lower_err or "404" in error_str:
                    reason = f"{model} not available"
                else:
                    reason = error_str[:120]

                attempts.append({"model": model, "status": "failed", "reason": reason})

                if any(tok in lower_err for tok in ("400", "403", "404", "model_not_found", "does not have access", "invalid_value")):
                    continue
                raise ImageGenerationError(f"OpenAI image error on {model}: {reason}", attempts) from e

        raise ImageGenerationError("No OpenAI image models available", attempts)

    def supports_image_references(self) -> bool:
        return True

    async def generate_image_with_references(
        self,
        prompt: str,
        reference_images: List[Tuple[bytes, str]],
        aspect_ratio: str = "16:9",
    ) -> Dict[str, Any]:
        if not reference_images:
            raise ValueError("At least one reference image is required")

        extension_by_type = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
        files = []
        for index, (image_bytes, media_type) in enumerate(reference_images, start=1):
            extension = extension_by_type.get(media_type)
            if not extension:
                raise ValueError(f"Unsupported reference image type: {media_type}")
            files.append((f"character-reference-{index}.{extension}", image_bytes, media_type))

        try:
            response = await self.client.images.edit(
                model="gpt-image-1",
                image=files,
                prompt=prompt,
                input_fidelity="high",
                size={"16:9": "1536x1024", "9:16": "1024x1536", "1:1": "1024x1024"}.get(
                    aspect_ratio, "1536x1024"
                ),
                quality="medium",
                n=1,
            )
        except Exception as exc:
            reason = str(exc)[:120]
            raise ImageGenerationError(
                f"OpenAI reference-conditioned image error: {reason}",
                [{"model": "gpt-image-1", "status": "failed", "reason": reason}],
            ) from exc

        item = response.data[0]
        image_url = getattr(item, "url", None)
        if not image_url and getattr(item, "b64_json", None):
            image_url = f"data:image/png;base64,{item.b64_json}"
        if not image_url:
            raise ImageGenerationError(
                "OpenAI reference-conditioned image response was empty",
                [{"model": "gpt-image-1", "status": "failed", "reason": "Empty image response"}],
            )

        return {
            "image_url": image_url,
            "model_used": "gpt-image-1",
            "provider": "OpenAI",
            "attempts": [{"model": "gpt-image-1", "status": "success", "reference_images": len(files)}],
            "reference_images_used": len(files),
        }

    async def verify_connection(self) -> Dict[str, Any]:
        try:
            await self.client.models.list()
            return {"status": "success", "message": "Connected to OpenAI"}
        except Exception as e:
            return {"status": "error", "message": f"OpenAI Error: {str(e)}"}

    async def list_models(self) -> List[Dict[str, Any]]:
        try:
            models = await self.client.models.list()
            all_models = [{"id": m.id, "name": m.id} for m in models.data]
            all_models.sort(key=lambda x: ("gpt" not in x["id"], x["id"]))
            return all_models
        except Exception:
            return [{"id": "gpt-4o", "name": "gpt-4o"}, {"id": "gpt-4.1", "name": "gpt-4.1"}]

    def get_name(self) -> str:
        return "OpenAI"

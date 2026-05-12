import json
from typing import Any

import google.generativeai as genai
from PIL import Image

from backend.config import settings


class GeminiClient:
    def __init__(self):
        self.enabled = bool(settings.gemini_api_key)
        if self.enabled:
            genai.configure(api_key=settings.gemini_api_key)
            self.model = genai.GenerativeModel(settings.gemini_model)
        else:
            self.model = None

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        if not self.enabled or not self.model:
            return None

        try:
            response = self.model.generate_content(
                [
                    {"role": "user", "parts": [system_prompt.strip()]},
                    {"role": "user", "parts": [user_prompt.strip()]},
                ],
                generation_config={"response_mime_type": "application/json"},
            )
            text = response.text if hasattr(response, "text") else "{}"
            return json.loads(text)
        except Exception:
            return None

    def analyze_image_json(self, image_path: str, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        if not self.enabled or not self.model:
            return None

        try:
            with Image.open(image_path) as image:
                response = self.model.generate_content(
                    [
                        system_prompt.strip(),
                        user_prompt.strip(),
                        image.copy(),
                    ],
                    generation_config={"response_mime_type": "application/json"},
                )
            text = response.text if hasattr(response, "text") else "{}"
            return json.loads(text)
        except Exception:
            return None

    def analyze_pil_json(self, image: Image.Image, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        if not self.enabled or not self.model:
            return None

        try:
            response = self.model.generate_content(
                [
                    system_prompt.strip(),
                    user_prompt.strip(),
                    image.copy(),
                ],
                generation_config={"response_mime_type": "application/json"},
            )
            text = response.text if hasattr(response, "text") else "{}"
            return json.loads(text)
        except Exception:
            return None

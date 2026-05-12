from typing import Any

from backend.agents.gemini_client import GeminiClient
from backend.prompts.agent_prompts import GAP_AGENT_SYSTEM, GAP_AGENT_TEMPLATE


class GapDetectionAgent:
    def __init__(self):
        self.client = GeminiClient()

    def run(self, outfit_plan: dict[str, Any], wardrobe_items: list[dict[str, Any]]) -> dict[str, Any]:
        prompt = GAP_AGENT_TEMPLATE.format(outfit_plan=outfit_plan, wardrobe_items=wardrobe_items)
        llm_result = self.client.generate_json(GAP_AGENT_SYSTEM, prompt)
        if llm_result:
            return llm_result

        suggested_outfit = outfit_plan.get("suggested_outfit", {})
        missing_items = []
        for category in ("top", "bottom", "shoes"):
            if not suggested_outfit.get(category):
                missing_items.append(category.title())

        return {
            "missing_items": missing_items,
            "reasoning": "Missing categories are inferred from empty outfit slots.",
        }

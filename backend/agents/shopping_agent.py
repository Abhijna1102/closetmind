from typing import Any

from backend.agents.gemini_client import GeminiClient
from backend.prompts.agent_prompts import SHOPPING_AGENT_SYSTEM, SHOPPING_AGENT_TEMPLATE
from backend.tools.shopping_tool import build_shopping_links


class ShoppingSuggestionAgent:
    def __init__(self):
        self.client = GeminiClient()

    def run(self, missing_items: list[str], occasion: str, style_preference: str) -> list[dict[str, Any]]:
        if not missing_items:
            return []

        prompt = SHOPPING_AGENT_TEMPLATE.format(
            missing_items=missing_items,
            occasion=occasion,
            style_preference=style_preference,
        )
        llm_result = self.client.generate_json(SHOPPING_AGENT_SYSTEM, prompt)
        raw_suggestions = llm_result.get("suggestions", []) if llm_result else []
        if not raw_suggestions:
            raw_suggestions = [{"item_name": item, "budget_note": "under Rs 2000"} for item in missing_items]

        suggestions = []
        for suggestion in raw_suggestions:
            item_name = suggestion["item_name"]
            links = build_shopping_links(item_name=item_name, budget_note=suggestion.get("budget_note", "under Rs 2000"))
            suggestions.append(
                {
                    "item_name": item_name,
                    "search_query": links["search_query"],
                    "amazon_link": links["amazon_link"],
                    "myntra_link": links["myntra_link"],
                    "ajio_link": links["ajio_link"],
                }
            )
        return suggestions

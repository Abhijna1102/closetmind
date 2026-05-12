from typing import Any


class OutfitPlannerAgent:
    def __init__(self):
        pass

    def _style_tokens(self, item: dict[str, Any]) -> set[str]:
        raw = str(item.get("style", "casual")).lower()
        return {token.strip() for token in raw.split(",") if token.strip()}

    def _style_score(self, item: dict[str, Any], target_style: str) -> int:
        item_styles = self._style_tokens(item)
        score = 0
        if target_style in item_styles:
            score += 4
        elif target_style in ("casual", "minimal") and item_styles.intersection({"casual", "sporty", "streetwear"}):
            score += 2
        elif target_style == "formal" and "formal" in item_styles:
            score += 2
        elif target_style in ("party", "streetwear") and item_styles.intersection({"party", "sporty", "streetwear"}):
            score += 2
        return score

    def _weather_score(self, item: dict[str, Any], weather: dict[str, Any]) -> int:
        condition = str(weather.get("condition", "")).lower()
        temperature = float(weather.get("temperature_c", 25))
        score = 0
        if temperature >= 30 and item["type"] in ("shirt", "pants"):
            score += 2
        if "rain" in condition and item["type"] in ("shoes", "jacket"):
            score += 2
        return score

    def _palette_score(self, item: dict[str, Any], preferred_colors: list[str], avoided_colors: list[str]) -> int:
        color = str(item.get("color", "")).lower()
        score = 0
        if color in [value.lower() for value in preferred_colors]:
            score += 3
        if color in [value.lower() for value in avoided_colors]:
            score -= 3
        return score

    def _pick_best(
        self,
        candidates: list[dict[str, Any]],
        blocked_ids: set[int],
        target_style: str,
        weather: dict[str, Any],
        preferred_colors: list[str],
        avoided_colors: list[str],
        blocked_color: str | None = None,
    ) -> dict[str, Any] | None:
        if not candidates:
            return None

        def rank(item: dict[str, Any]) -> tuple[int, int, int]:
            avoid_penalty = 0 if item["item_id"] not in blocked_ids else -6
            color_bonus = 0 if not blocked_color or item["color"] != blocked_color else -2
            return (
                self._style_score(item, target_style)
                + self._weather_score(item, weather)
                + self._palette_score(item, preferred_colors, avoided_colors)
                + avoid_penalty
                + color_bonus,
                int(item["item_id"]),
                0,
            )

        ranked = sorted(candidates, key=rank, reverse=True)
        for item in ranked:
            if item["item_id"] not in blocked_ids:
                return item
        return ranked[0]

    def run(
        self,
        wardrobe_items: list[dict[str, Any]],
        weather: dict[str, Any],
        occasion: str,
        style_preference: str,
        recent_history: list[dict[str, Any]],
        profile_palette: dict[str, Any] | None,
        clothing_mode: str = "western",
        color_preference: str = "",
        mood: str = "confident",
    ) -> dict[str, Any]:
        target_style = style_preference.lower()
        preferred_colors = (profile_palette or {}).get("best_colors", [])
        avoided_colors = (profile_palette or {}).get("avoid_colors", [])
        blocked_ids = {
            item_id
            for history in recent_history
            for item_id in history.get("item_ids", [])
            if item_id is not None
        }

        mode = clothing_mode.lower()
        filtered_items = [item for item in wardrobe_items if mode == "all" or item.get("category_group", "western") == mode]
        source_items = filtered_items or wardrobe_items
        shirts = [item for item in source_items if item["type"] in ("shirt", "jacket", "kurta", "ethnic jacket", "indo-western")]
        bottoms = [item for item in source_items if item["type"] in ("pants", "dress", "saree", "lehenga", "dupatta", "sherwani")]
        shoes = [item for item in wardrobe_items if item["type"] == "shoes"]
        accessories = [item for item in wardrobe_items if item["type"] == "accessory"]

        top = self._pick_best(shirts, blocked_ids, target_style, weather, preferred_colors, avoided_colors)
        bottom = self._pick_best(
            bottoms,
            blocked_ids,
            target_style,
            weather,
            preferred_colors,
            avoided_colors,
            blocked_color=top["color"] if top else None,
        )
        shoes_item = self._pick_best(shoes, blocked_ids, target_style, weather, preferred_colors, avoided_colors)

        accessory_items = []
        for accessory in accessories:
            if len(accessory_items) >= 2:
                break
            if accessory["item_id"] not in blocked_ids:
                accessory_items.append(accessory)
        if not accessory_items:
            accessory_items = accessories[:2]

        recent_note = ""
        if recent_history:
            recent_note = " I also tried to avoid pieces you marked as worn recently."

        reasoning = (
            f"This outfit fits a {occasion} plan with a {style_preference} style preference and current weather needs."
            f" {weather.get('recommendation', 'Dress comfortably.')}{recent_note}"
        )
        if preferred_colors:
            reasoning += f" It also leans toward your flattering palette: {', '.join(preferred_colors[:3])}."
        if color_preference:
            reasoning += f" Your stated color preference was {color_preference}."
        reasoning += f" The selected styling mood is {mood.lower()}."

        slots_filled = sum(1 for item in [top, bottom, shoes_item] if item)
        confidence_score = round(min(0.98, 0.55 + (slots_filled * 0.12) + (0.08 if preferred_colors else 0) + (0.05 if filtered_items else 0)), 2)

        return {
            "suggested_outfit": {
                "top": top["label"] if top else None,
                "bottom": bottom["label"] if bottom else None,
                "shoes": shoes_item["label"] if shoes_item else None,
                "accessories": [item["label"] for item in accessory_items],
            },
            "selected_items": {
                "top": top,
                "bottom": bottom,
                "shoes": shoes_item,
                "accessories": accessory_items,
            },
            "reasoning": reasoning,
            "confidence_score": confidence_score,
        }

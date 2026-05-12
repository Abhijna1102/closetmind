import json
from datetime import date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from backend.agents.gap_agent import GapDetectionAgent
from backend.agents.outfit_agent import OutfitPlannerAgent
from backend.agents.shopping_agent import ShoppingSuggestionAgent
from backend.database.models import AgentMemory, OutfitHistory, User, UserProfile, WardrobeItem
from backend.tools.weather_tool import get_weather


class ClosetMindOrchestrator:
    def __init__(self):
        self.outfit_agent = OutfitPlannerAgent()
        self.gap_agent = GapDetectionAgent()
        self.shopping_agent = ShoppingSuggestionAgent()

    def _serialize_wardrobe(self, wardrobe_items: list[WardrobeItem]) -> list[dict[str, Any]]:
        return [
            {
                "item_id": item.item_id,
                "type": item.type,
                "color": item.color,
                "style": item.style,
                "label": item.label,
                "image_path": item.image_path,
            }
            for item in wardrobe_items
        ]

    def _recent_history(self, db: Session, user_id: int) -> list[dict[str, Any]]:
        since_date = date.today() - timedelta(days=3)
        history_rows = (
            db.query(OutfitHistory)
            .filter(OutfitHistory.user_id == user_id, OutfitHistory.worn_on >= since_date)
            .order_by(OutfitHistory.worn_on.desc(), OutfitHistory.created_at.desc())
            .all()
        )
        parsed_history = []
        for row in history_rows:
            accessory_ids = json.loads(row.accessory_item_ids or "[]")
            item_ids = [row.top_item_id, row.bottom_item_id, row.shoes_item_id, *accessory_ids]
            parsed_history.append(
                {
                    "worn_on": row.worn_on.isoformat(),
                    "item_ids": [item_id for item_id in item_ids if item_id is not None],
                }
            )
        return parsed_history

    def _build_visual_payload(self, selected_items: dict[str, Any]) -> dict[str, Any]:
        return {
            "top": selected_items.get("top"),
            "bottom": selected_items.get("bottom"),
            "shoes": selected_items.get("shoes"),
            "accessories": selected_items.get("accessories", []),
        }

    def run(
        self,
        db: Session,
        user: User,
        occasion: str,
        style_preference: str,
        city: str,
        country_code: str,
        mood: str = "confident",
        budget: str = "flexible",
        fit_preference: str = "regular",
        dress_code: str = "smart casual",
        clothing_mode: str = "western",
        color_preference: str = "",
    ):
        wardrobe_items = (
            db.query(WardrobeItem)
            .filter(WardrobeItem.user_id == user.user_id)
            .order_by(WardrobeItem.created_at.desc())
            .all()
        )
        wardrobe_payload = self._serialize_wardrobe(wardrobe_items)
        weather = get_weather(city=city, country_code=country_code)
        recent_history = self._recent_history(db, user.user_id)
        profile = db.query(UserProfile).filter(UserProfile.user_id == user.user_id).first()
        profile_palette = (
            {
                "best_colors": json.loads(profile.best_colors or "[]"),
                "avoid_colors": json.loads(profile.avoid_colors or "[]"),
                "undertone": profile.undertone,
                "season": profile.season,
            }
            if profile
            else None
        )

        outfit_plan = self.outfit_agent.run(
            wardrobe_items=wardrobe_payload,
            weather=weather,
            occasion=occasion,
            style_preference=style_preference,
            recent_history=recent_history,
            profile_palette=profile_palette,
            clothing_mode=clothing_mode,
            color_preference=color_preference,
            mood=mood,
        )
        gap_report = self.gap_agent.run(outfit_plan=outfit_plan, wardrobe_items=wardrobe_payload)
        shopping_suggestions = self.shopping_agent.run(
            missing_items=gap_report.get("missing_items", []),
            occasion=occasion,
            style_preference=style_preference,
        )
        outfit_visual = self._build_visual_payload(outfit_plan.get("selected_items", {}))

        memory = AgentMemory(
            user_id=user.user_id,
            occasion=occasion,
            style_preference=style_preference,
            weather_summary=json.dumps(weather),
            outfit_json=json.dumps(
                {
                    "suggested_outfit": outfit_plan.get("suggested_outfit", {}),
                    "outfit_visual": outfit_visual,
                    "reasoning": outfit_plan.get("reasoning", ""),
                    "confidence_score": outfit_plan.get("confidence_score", 0.82),
                    "profile_palette": profile_palette or {},
                    "missing_items": gap_report.get("missing_items", []),
                    "shopping_suggestions": shopping_suggestions,
                    "budget": budget,
                    "fit_preference": fit_preference,
                    "dress_code": dress_code,
                }
            ),
        )
        db.add(memory)
        db.commit()
        db.refresh(memory)

        return {
            "suggested_outfit": outfit_plan.get("suggested_outfit", {}),
            "outfit_visual": outfit_visual,
            "reasoning": outfit_plan.get("reasoning", ""),
            "confidence_score": outfit_plan.get("confidence_score", 0.82),
            "missing_items": gap_report.get("missing_items", []),
            "shopping_suggestions": shopping_suggestions,
            "weather": weather,
            "memory_id": memory.memory_id,
        }

import json
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.agents.orchestrator import ClosetMindOrchestrator
from backend.database.database import get_db
from backend.database.models import OutfitHistory, User, UserProfile, WardrobeItem
from backend.dependencies import get_current_user
from backend.schemas import MessageResponse, OutfitHistoryRead, OutfitRequest, OutfitResponse, WearOutfitRequest
from backend.tools.shopping_tool import build_shopping_links


router = APIRouter(prefix="/outfits", tags=["Outfits"])
orchestrator = ClosetMindOrchestrator()


def _item_snapshot(item: WardrobeItem | None) -> dict | None:
    if not item:
        return None
    return {
        "item_id": item.item_id,
        "type": item.type,
        "color": item.color,
        "style": item.style,
        "label": item.label,
        "image_path": item.image_path,
    }


def _history_visual(db: Session, entry: OutfitHistory) -> dict:
    accessory_ids = json.loads(entry.accessory_item_ids or "[]")
    item_ids = [item_id for item_id in [entry.top_item_id, entry.bottom_item_id, entry.shoes_item_id, *accessory_ids] if item_id]
    item_map = {
        item.item_id: item
        for item in db.query(WardrobeItem).filter(WardrobeItem.item_id.in_(item_ids)).all()
    } if item_ids else {}
    return {
        "top": _item_snapshot(item_map.get(entry.top_item_id)),
        "bottom": _item_snapshot(item_map.get(entry.bottom_item_id)),
        "shoes": _item_snapshot(item_map.get(entry.shoes_item_id)),
        "accessories": [_item_snapshot(item_map.get(item_id)) for item_id in accessory_ids if item_map.get(item_id)],
    }


@router.post("/generate", response_model=OutfitResponse)
def generate_outfit(
    payload: OutfitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return orchestrator.run(
        db=db,
        user=current_user,
        occasion=payload.occasion,
        style_preference=payload.style_preference,
        city=payload.city,
        country_code=payload.country_code,
        mood=payload.mood,
        budget=payload.budget,
        fit_preference=payload.fit_preference,
        dress_code=payload.dress_code,
        clothing_mode=payload.clothing_mode,
        color_preference=payload.color_preference,
    )


@router.post("/wear", response_model=MessageResponse)
def mark_outfit_as_worn(
    payload: WearOutfitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing_entry = (
        db.query(OutfitHistory)
        .filter(OutfitHistory.user_id == current_user.user_id, OutfitHistory.worn_on == date.today())
        .first()
    )

    if existing_entry:
        existing_entry.occasion = payload.occasion
        existing_entry.style_preference = payload.style_preference
        existing_entry.top_item_id = payload.top_item_id
        existing_entry.bottom_item_id = payload.bottom_item_id
        existing_entry.shoes_item_id = payload.shoes_item_id
        existing_entry.accessory_item_ids = json.dumps(payload.accessory_item_ids)
    else:
        entry = OutfitHistory(
            user_id=current_user.user_id,
            worn_on=date.today(),
            occasion=payload.occasion,
            style_preference=payload.style_preference,
            top_item_id=payload.top_item_id,
            bottom_item_id=payload.bottom_item_id,
            shoes_item_id=payload.shoes_item_id,
            accessory_item_ids=json.dumps(payload.accessory_item_ids),
        )
        db.add(entry)

    db.commit()
    return MessageResponse(message="Today's outfit has been saved to history.")


@router.get("/history", response_model=list[OutfitHistoryRead])
def list_outfit_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entries = (
        db.query(OutfitHistory)
        .filter(OutfitHistory.user_id == current_user.user_id)
        .order_by(OutfitHistory.worn_on.desc(), OutfitHistory.created_at.desc())
        .limit(20)
        .all()
    )

    return [
        OutfitHistoryRead(
            history_id=entry.history_id,
            worn_on=entry.worn_on,
            occasion=entry.occasion,
            style_preference=entry.style_preference,
            top_item_id=entry.top_item_id,
            bottom_item_id=entry.bottom_item_id,
            shoes_item_id=entry.shoes_item_id,
            accessory_item_ids=json.loads(entry.accessory_item_ids or "[]"),
            outfit_visual=_history_visual(db, entry),
            created_at=entry.created_at,
        )
        for entry in entries
    ]


@router.get("/style-shop")
def style_shop(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wardrobe = db.query(WardrobeItem).filter(WardrobeItem.user_id == current_user.user_id).all()
    colors = {item.color.lower() for item in wardrobe}
    types = {item.type.lower() for item in wardrobe}
    styles = {
        token.strip()
        for item in wardrobe
        for token in item.style.lower().split(",")
        if token.strip()
    }
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.user_id).first()
    best_colors = json.loads(profile.best_colors or "[]") if profile else []

    ideas: list[str] = []
    if "accessory" not in types:
        ideas.append("Minimal silver watch")
        ideas.append("Leather belt")
    if "jacket" not in types:
        ideas.append("Neutral overshirt")
    if "shoes" in types and "white" in colors:
        ideas.append("Black loafers")
    if "formal" in styles:
        ideas.append("Structured tote bag")
    if "casual" in styles or not styles:
        ideas.append("Classic denim jacket")
    if "party" in styles:
        ideas.append("Statement bracelet")
    for color in best_colors[:2]:
        ideas.append(f"{color.title()} layering shirt")
        ideas.append(f"{color.title()} statement accessory")
    if not ideas:
        ideas = ["White sneakers", "Minimal watch", "Layering shirt"]

    unique_ideas: list[str] = []
    for idea in ideas:
        if idea not in unique_ideas:
            unique_ideas.append(idea)

    suggestions = []
    for idea in unique_ideas[:6]:
        links = build_shopping_links(idea, "under Rs 2500")
        suggestions.append(
            {
                "item_name": idea,
                "search_query": links["search_query"],
                "amazon_link": links["amazon_link"],
                "myntra_link": links["myntra_link"],
                "ajio_link": links["ajio_link"],
            }
        )
    return suggestions

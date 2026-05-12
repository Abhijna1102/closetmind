import json
import re

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.agents.orchestrator import ClosetMindOrchestrator
from backend.database.database import get_db
from backend.database.models import User, UserProfile, WardrobeItem
from backend.dependencies import get_current_user
from backend.schemas import AssistantQuery, AssistantResponse, AssistantShopRequest
from backend.tools.shopping_tool import build_shopping_links, fetch_live_product_suggestions


router = APIRouter(prefix="/assistant", tags=["Assistant"])
orchestrator = ClosetMindOrchestrator()

TYPE_SYNONYMS = {
    "shirt": ["shirt", "top", "tee", "tshirt", "kurta", "blouse"],
    "pants": ["pant", "pants", "jean", "jeans", "trouser", "trousers", "bottom"],
    "dress": ["dress", "gown"],
    "jacket": ["jacket", "hoodie", "blazer", "coat"],
    "shoes": ["shoe", "shoes", "sneaker", "sneakers", "loafer", "loafers", "heel", "heels", "boot", "boots", "sandal"],
    "accessory": ["watch", "belt", "bag", "cap", "scarf", "bracelet", "accessory", "accessories"],
}
COLOR_WORDS = ["black", "white", "blue", "red", "green", "yellow", "pink", "brown", "grey", "beige", "olive", "navy", "cream", "camel", "sage"]
STYLE_WORDS = ["casual", "formal", "party", "sporty", "streetwear", "traditional", "minimal"]
OCCASION_WORDS = ["college", "office", "party", "travel", "date", "wedding"]
PRODUCT_KEYWORDS = [
    "lipstick",
    "lipsticks",
    "lip gloss",
    "compact",
    "foundation",
    "concealer",
    "blush",
    "eyeliner",
    "mascara",
    "serum",
    "moisturizer",
    "perfume",
    "makeup",
    "skincare",
    "sunscreen",
    "bag",
    "bags",
    "heels",
    "heels",
    "loafers",
    "boots",
    "sandals",
    "dress shoes",
    "products",
]
SHOPPING_CONTEXT_WORDS = ["skin tone", "warm tone", "cool tone", "palette", "products", "buy", "under", "for women", "for men"]
CLOSET_CONTEXT_WORDS = ["do i have", "in my closet", "in my wardrobe", "from my closet", "from my wardrobe", "own", "already have"]
SHOPPING_REQUEST_WORDS = ["show me", "find", "find me", "get me", "need", "buy", "fetch", "shop", "shopping", "under"]


def _snapshot(item: WardrobeItem) -> dict:
    return {
        "item_id": item.item_id,
        "type": item.type,
        "color": item.color,
        "style": item.style,
        "label": item.label,
        "image_path": item.image_path,
    }


def _parse_type(message: str) -> str | None:
    lowered = message.lower()
    for canonical, words in TYPE_SYNONYMS.items():
        if any(word in lowered for word in words):
            return canonical
    return None


def _parse_colors(message: str) -> list[str]:
    lowered = message.lower()
    return [color for color in COLOR_WORDS if re.search(rf"\b{re.escape(color)}\b", lowered)]


def _parse_style(message: str) -> str | None:
    lowered = message.lower()
    for style in STYLE_WORDS:
        if style in lowered:
            return style
    return None


def _parse_occasion(message: str) -> str | None:
    lowered = message.lower()
    for occasion in OCCASION_WORDS:
        if occasion in lowered:
            return occasion.title()
    return None


def _route_intent(message: str) -> str:
    lowered = message.lower()
    if any(phrase in lowered for phrase in CLOSET_CONTEXT_WORDS) or any(
        phrase in lowered for phrase in ["find my", "have any", "show my", "my wardrobe", "my closet"]
    ):
        return "wardrobe_lookup"
    if any(keyword in lowered for keyword in PRODUCT_KEYWORDS) or any(keyword in lowered for keyword in SHOPPING_CONTEXT_WORDS):
        return "shopping_request"
    if any(phrase in lowered for phrase in ["suit me", "look good", "my colors", "palette"]):
        return "style_advice"
    if any(phrase in lowered for phrase in ["wear", "outfit", "pair", "what can i wear", "match with", "i want", "style me"]):
        return "outfit_request"
    if any(phrase in lowered for phrase in SHOPPING_REQUEST_WORDS):
        if any(phrase in lowered for phrase in ["for women", "for men", "unisex", "under", "price", "budget", "skin tone"]):
            return "shopping_request"
        if _parse_type(lowered) or _parse_colors(lowered):
            return "shopping_request"
    return "wardrobe_lookup" if _parse_type(lowered) or _parse_colors(lowered) else "style_advice"


def _filter_wardrobe(
    db: Session,
    user_id: int,
    item_type: str | None,
    colors: list[str],
    style: str | None,
) -> list[WardrobeItem]:
    query = db.query(WardrobeItem).filter(WardrobeItem.user_id == user_id)
    if item_type:
        query = query.filter(WardrobeItem.type == item_type)
    items = query.order_by(WardrobeItem.created_at.desc()).all()
    filtered = []
    for item in items:
        if colors and not any(color in item.color.lower() or color in item.label.lower() for color in colors):
            continue
        if style and style not in item.style.lower():
            continue
        filtered.append(item)
    return filtered


def _build_requested_name(colors: list[str], style: str | None, item_type: str | None, fallback: str) -> str:
    parts = [color.title() for color in colors]
    if style:
        parts.append(style.title())
    if item_type:
        parts.append(item_type.title())
    if parts:
        return " ".join(parts).strip()
    cleaned = fallback.strip().rstrip("?")
    for prefix in ["show me", "find me", "get me", "i need", "buy", "fetch", "do i have"]:
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()
    return cleaned.title() or fallback.title()


def _parse_gender_preference(message: str) -> str | None:
    lowered = message.lower()
    if any(word in lowered for word in ["women", "woman", "female", "girl", "ladies", "lady"]):
        return "women"
    if any(word in lowered for word in ["men", "man", "male", "boy", "gents", "gentlemen"]):
        return "men"
    if "unisex" in lowered:
        return "unisex"
    return None


def _audience_label(message: str, profile: UserProfile | None) -> str:
    explicit = _parse_gender_preference(message)
    if explicit:
        return explicit
    if profile and getattr(profile, "gender_identity", ""):
        return profile.gender_identity
    return "women"


def _decorate_query_for_audience(requested_name: str, audience: str) -> str:
    audience_term = {"women": "for women", "men": "for men", "unisex": "unisex"}.get(audience, "")
    return f"{requested_name} {audience_term}".strip()


def _shopping_payload(requested_name: str, audience: str, budget_note: str = "under Rs 2500") -> tuple[list[dict], list[dict]]:
    audience_query = _decorate_query_for_audience(requested_name, audience)
    links = build_shopping_links(audience_query, budget_note)
    live_products = fetch_live_product_suggestions(audience_query, budget_note)
    shopping_suggestions = [
        {
            "item_name": audience_query,
            "search_query": links["search_query"],
            "amazon_link": links["amazon_link"],
            "myntra_link": links["myntra_link"],
            "ajio_link": links["ajio_link"],
        }
    ]
    return shopping_suggestions, live_products


@router.post("/query", response_model=AssistantResponse)
def assistant_query(
    payload: AssistantQuery,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    message = payload.message.strip()
    intent = _route_intent(message)
    item_type = _parse_type(message)
    colors = _parse_colors(message)
    style = _parse_style(message)
    occasion = _parse_occasion(message) or "College"
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.user_id).first()
    audience = _audience_label(message, profile)

    if intent == "wardrobe_lookup":
        matches = _filter_wardrobe(db, current_user.user_id, item_type, colors, style)
        if matches:
            labels = ", ".join(item.label for item in matches[:3])
            answer = f"Yes, I found {len(matches)} matching item(s) in your wardrobe. Best matches: {labels}."
            if colors:
                found_colors = {color for color in colors if any(color in item.color.lower() or color in item.label.lower() for item in matches)}
                missing_colors = [color for color in colors if color not in found_colors]
                if missing_colors and found_colors:
                    answer += f" I found {' and '.join(found_colors)} items, but not {' and '.join(missing_colors)} ones yet."
        else:
            requested_name = _build_requested_name(colors, style, item_type, message)
            answer = f"I couldn't find {requested_name} in your wardrobe. Do you want me to fetch shopping options for it?"
        return AssistantResponse(
            intent=intent,
            answer=answer,
            matched_items=[_snapshot(item) for item in matches[:6]],
            needs_shopping_help=not matches,
            shopping_query=_build_requested_name(colors, style, item_type, message) if not matches else None,
        )

    if intent == "shopping_request":
        requested_name = _build_requested_name(colors, style, item_type, message)
        shopping_suggestions, live_products = _shopping_payload(requested_name, audience, "under Rs 2500")
        return AssistantResponse(
            intent=intent,
            answer=f"I found shopping options for {requested_name} tailored for {audience}.",
            shopping_suggestions=shopping_suggestions,
            live_products=live_products,
        )

    if intent == "style_advice":
        if profile:
            best_colors = json.loads(profile.best_colors or "[]")
            avoid_colors = json.loads(profile.avoid_colors or "[]")
            answer = (
                f"Your palette leans {profile.undertone} with a {profile.season} season. "
                f"Good colors for you include {', '.join(best_colors[:3])}. "
                f"Use less of {', '.join(avoid_colors[:2])}."
            )
        else:
            answer = "Complete your profile photo first, and I can give more personal color advice."
        return AssistantResponse(intent=intent, answer=answer)

    outfit_result = orchestrator.run(
        db=db,
        user=current_user,
        occasion=occasion,
        style_preference=style or "Casual",
        city=payload.city,
        country_code=payload.country_code,
    )
    answer = "I planned an outfit from your wardrobe based on your request."
    requested_matches = _filter_wardrobe(db, current_user.user_id, item_type, colors, style)
    if requested_matches:
        answer += " I also found wardrobe pieces that match the colors or categories you mentioned."
    elif item_type or colors or style:
        requested_name = _build_requested_name(colors, style, item_type, message)
        if requested_name:
            shopping_suggestions, live_products = _shopping_payload(requested_name, audience, "under Rs 2500")
            outfit_result["shopping_suggestions"] = shopping_suggestions + outfit_result.get("shopping_suggestions", [])
            outfit_result["live_products"] = live_products
            answer += " I could not find that exact piece in your wardrobe, so I added a shopping option too."
    return AssistantResponse(
        intent="outfit_request",
        answer=answer,
        matched_items=[_snapshot(item) for item in requested_matches[:4]],
        suggested_outfit=outfit_result.get("suggested_outfit", {}),
        outfit_visual=outfit_result.get("outfit_visual", {}),
        shopping_suggestions=outfit_result.get("shopping_suggestions", []),
        live_products=outfit_result.get("live_products", []),
    )


@router.post("/shop", response_model=AssistantResponse)
def assistant_shop(
    payload: AssistantShopRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    requested_name = payload.query.strip()
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.user_id).first()
    audience = _audience_label(requested_name, profile)
    shopping_suggestions, live_products = _shopping_payload(requested_name, audience, payload.budget_note)
    answer = (
        f"I fetched shopping help for {requested_name}. "
        "Here are direct marketplace links"
        + (" plus live product options." if live_products else ".")
    )
    return AssistantResponse(
        intent="shopping_request",
        answer=answer,
        shopping_suggestions=shopping_suggestions,
        live_products=live_products,
    )

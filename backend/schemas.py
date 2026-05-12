from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class MessageResponse(BaseModel):
    message: str


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    role: str = "user"
    style_preferences: str = ""


class UserRead(BaseModel):
    user_id: int
    email: EmailStr
    role: str = "user"
    profile_photo: str = ""
    style_preferences: str = ""
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class WardrobeItemRead(BaseModel):
    item_id: int
    user_id: int
    type: str
    color: str
    style: str
    image_path: str
    label: str
    category_group: str = "western"
    season: str = "all-season"
    fabric: str = "unknown"
    tags: list[str] = Field(default_factory=list)
    is_favorite: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class WardrobeItemUpdate(BaseModel):
    type: str
    color: str
    style: str
    label: str | None = None
    category_group: str = "western"
    season: str = "all-season"
    fabric: str = "unknown"
    tags: list[str] = Field(default_factory=list)
    is_favorite: bool = False


class WardrobeAnalyzeResponse(BaseModel):
    temp_token: str
    image_path: str
    type: str
    color: str
    style: str
    label: str
    category_group: str = "western"
    season: str = "all-season"
    fabric: str = "unknown"
    tags: list[str] = Field(default_factory=list)


class WardrobeConfirmCreate(BaseModel):
    temp_token: str
    type: str
    color: str
    style: str
    label: str | None = None
    category_group: str = "western"
    season: str = "all-season"
    fabric: str = "unknown"
    tags: list[str] = Field(default_factory=list)
    is_favorite: bool = False


class OutfitRequest(BaseModel):
    occasion: str
    style_preference: str
    city: str = "Delhi"
    country_code: str = "IN"
    mood: str = "confident"
    budget: str = "flexible"
    fit_preference: str = "regular"
    dress_code: str = "smart casual"
    clothing_mode: str = "western"
    color_preference: str = ""


class ShoppingSuggestion(BaseModel):
    item_name: str
    amazon_link: str
    myntra_link: str
    search_query: str
    ajio_link: str | None = None


class ShoppingProduct(BaseModel):
    title: str
    product_url: str
    source: str = ""
    price: str = ""
    rating: str | None = None
    review_count: str | None = None
    description: str = ""
    thumbnail_url: str | None = None


class WardrobeItemSnapshot(BaseModel):
    item_id: int
    type: str
    color: str
    style: str
    label: str
    image_path: str
    category_group: str = "western"
    season: str = "all-season"
    tags: list[str] = Field(default_factory=list)


class OutfitResponse(BaseModel):
    suggested_outfit: dict[str, Any]
    outfit_visual: dict[str, Any]
    reasoning: str
    confidence_score: float = 0.82
    missing_items: list[str]
    shopping_suggestions: list[ShoppingSuggestion]
    weather: dict[str, Any]
    memory_id: int


class WearOutfitRequest(BaseModel):
    occasion: str
    style_preference: str
    top_item_id: int | None = None
    bottom_item_id: int | None = None
    shoes_item_id: int | None = None
    accessory_item_ids: list[int] = Field(default_factory=list)


class OutfitHistoryRead(BaseModel):
    history_id: int
    worn_on: date
    occasion: str
    style_preference: str
    top_item_id: int | None = None
    bottom_item_id: int | None = None
    shoes_item_id: int | None = None
    accessory_item_ids: list[int] = Field(default_factory=list)
    outfit_visual: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ProfileRead(BaseModel):
    profile_id: int | None = None
    full_name: str = ""
    phone_number: str = ""
    email: str = ""
    gender_identity: str = "women"
    style_identity: str = "casual"
    bio: str = ""
    photo_path: str = ""
    undertone: str = "neutral"
    season: str = "Soft Autumn"
    contrast_level: str = "medium"
    best_colors: list[str] = Field(default_factory=list)
    avoid_colors: list[str] = Field(default_factory=list)
    recommended_neutrals: list[str] = Field(default_factory=list)
    accent_colors: list[str] = Field(default_factory=list)
    metals: list[str] = Field(default_factory=list)
    style_guidance: str = ""
    validation_status: str = "pending"
    celebrity_inspiration: list[str] = Field(default_factory=list)


class ProfileSummary(BaseModel):
    full_name: str = ""
    gender_identity: str = "women"
    style_identity: str = "casual"
    undertone: str = "neutral"
    season: str = "Soft Autumn"
    contrast_level: str = "medium"
    best_colors: list[str] = Field(default_factory=list)
    avoid_colors: list[str] = Field(default_factory=list)


class DesignerClientCreate(BaseModel):
    client_email: EmailStr


class DesignerClientRead(BaseModel):
    link_id: int
    client_user_id: int
    client_email: EmailStr
    client_name: str = ""
    style_identity: str = "casual"
    wardrobe_count: int = 0
    created_at: datetime


class DesignerRecommendationCreate(BaseModel):
    user_id: int
    title: str = "Curated Look"
    notes: str
    moodboard: list[str] = Field(default_factory=list)
    schedule_for: str = ""


class DesignerRecommendationRead(BaseModel):
    recommendation_id: int
    designer_id: int
    user_id: int
    title: str
    notes: str
    moodboard: list[str] = Field(default_factory=list)
    schedule_for: str = ""
    created_at: datetime


class DesignerDashboardRead(BaseModel):
    total_clients: int
    total_recommendations: int
    pending_schedules: int
    clients: list[DesignerClientRead] = Field(default_factory=list)
    recommendations: list[DesignerRecommendationRead] = Field(default_factory=list)


class ImageValidationResponse(BaseModel):
    valid: bool
    code: str
    message: str
    confidence: float = 0.0


class AssistantQuery(BaseModel):
    message: str
    city: str = "Delhi"
    country_code: str = "IN"


class AssistantShopRequest(BaseModel):
    query: str
    budget_note: str = "under Rs 2500"


class AssistantResponse(BaseModel):
    intent: str
    answer: str
    matched_items: list[WardrobeItemSnapshot] = Field(default_factory=list)
    suggested_outfit: dict[str, Any] = Field(default_factory=dict)
    outfit_visual: dict[str, Any] = Field(default_factory=dict)
    shopping_suggestions: list[ShoppingSuggestion] = Field(default_factory=list)
    live_products: list[ShoppingProduct] = Field(default_factory=list)
    needs_shopping_help: bool = False
    shopping_query: str | None = None

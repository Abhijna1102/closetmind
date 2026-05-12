import json
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.config import TEMP_UPLOAD_DIR, UPLOAD_DIR
from backend.database.database import get_db
from backend.database.models import User, WardrobeItem
from backend.dependencies import get_current_user
from backend.schemas import (
    MessageResponse,
    WardrobeAnalyzeResponse,
    WardrobeConfirmCreate,
    WardrobeItemRead,
    WardrobeItemUpdate,
)
from backend.vision.image_classifier import classify_image


router = APIRouter(prefix="/wardrobe", tags=["Wardrobe"])

TRADITIONAL_TYPES = {"saree", "lehenga", "kurta", "sherwani", "dupatta", "ethnic jacket"}
FUSION_TYPES = {"indo-western", "contemporary ethnic", "street fusion"}


def _category_group_for(item_type: str) -> str:
    normalized = item_type.strip().lower()
    if normalized in TRADITIONAL_TYPES:
        return "traditional"
    if normalized in FUSION_TYPES:
        return "fusion"
    return "western"


def _save_temp_image(image: UploadFile, user_id: int) -> tuple[str, Path]:
    suffix = Path(image.filename or "item.jpg").suffix or ".jpg"
    token = f"{user_id}_{uuid.uuid4().hex}{suffix}"
    destination = TEMP_UPLOAD_DIR / token
    with destination.open("wb") as buffer:
        shutil.copyfileobj(image.file, buffer)
    return token, destination


def _to_item_read(item: WardrobeItem) -> WardrobeItemRead:
    return WardrobeItemRead(
        item_id=item.item_id,
        user_id=item.user_id,
        type=item.type,
        color=item.color,
        style=item.style,
        image_path=item.image_path,
        label=item.label,
        category_group=getattr(item, "category_group", "western"),
        season=getattr(item, "season", "all-season"),
        fabric=getattr(item, "fabric", "unknown"),
        tags=json.loads(getattr(item, "tags", "[]") or "[]"),
        is_favorite=bool(getattr(item, "is_favorite", 0)),
        created_at=item.created_at,
    )


@router.get("", response_model=list[WardrobeItemRead])
def list_wardrobe(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(WardrobeItem)
        .filter(WardrobeItem.user_id == current_user.user_id)
        .order_by(WardrobeItem.created_at.desc())
        .all()
    )
    return [_to_item_read(item) for item in items]


@router.post("/analyze", response_model=WardrobeAnalyzeResponse)
def analyze_clothing(
    image: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    token, destination = _save_temp_image(image, current_user.user_id)
    predicted = classify_image(str(destination))
    return WardrobeAnalyzeResponse(
        temp_token=token,
        image_path=str(destination.resolve()),
        type=predicted["clothing_type"],
        color=predicted["color"],
        style=predicted["style"],
        label=predicted["label"],
        category_group=_category_group_for(predicted["clothing_type"]),
        season="all-season",
        fabric="unknown",
        tags=[token.strip() for token in predicted["style"].split(",") if token.strip()],
    )


@router.post("/confirm", response_model=WardrobeItemRead)
def confirm_clothing(
    payload: WardrobeConfirmCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    temp_path = TEMP_UPLOAD_DIR / payload.temp_token
    if not temp_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Temporary upload not found")

    final_name = f"user_{current_user.user_id}_{payload.temp_token}".replace(" ", "_")
    final_path = UPLOAD_DIR / final_name
    shutil.move(str(temp_path), str(final_path))

    item = WardrobeItem(
        user_id=current_user.user_id,
        type=payload.type,
        color=payload.color,
        style=payload.style,
        image_path=str(final_path.resolve()),
        label=payload.label or f"{payload.color.title()} {payload.type.title()}",
        category_group=payload.category_group or _category_group_for(payload.type),
        season=payload.season,
        fabric=payload.fabric,
        tags=json.dumps(payload.tags),
        is_favorite=1 if payload.is_favorite else 0,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _to_item_read(item)


@router.delete("/{item_id}", response_model=MessageResponse)
def delete_clothing(item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = (
        db.query(WardrobeItem)
        .filter(WardrobeItem.item_id == item_id, WardrobeItem.user_id == current_user.user_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wardrobe item not found")

    image_path = Path(item.image_path)
    if image_path.exists():
        image_path.unlink()

    db.delete(item)
    db.commit()
    return MessageResponse(message="Wardrobe item deleted successfully")


@router.put("/{item_id}", response_model=WardrobeItemRead)
def update_clothing(
    item_id: int,
    payload: WardrobeItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(WardrobeItem)
        .filter(WardrobeItem.item_id == item_id, WardrobeItem.user_id == current_user.user_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wardrobe item not found")

    item.type = payload.type
    item.color = payload.color
    item.style = payload.style
    item.label = payload.label or f"{payload.color.title()} {payload.type.title()}"
    item.category_group = payload.category_group or _category_group_for(payload.type)
    item.season = payload.season
    item.fabric = payload.fabric
    item.tags = json.dumps(payload.tags)
    item.is_favorite = 1 if payload.is_favorite else 0
    db.commit()
    db.refresh(item)
    return _to_item_read(item)

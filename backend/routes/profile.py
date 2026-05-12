import json
import re
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.config import PROFILE_UPLOAD_DIR
from backend.database.database import get_db
from backend.database.models import User, UserProfile
from backend.dependencies import get_current_user
from backend.schemas import ProfileRead
from backend.vision.profile_color_analyzer import analyze_profile_photo, derive_profile_insights, serialize_color_list
from backend.vision.image_validation import validate_profile_image


router = APIRouter(prefix="/profile", tags=["Profile"])


def _to_profile_read(profile: UserProfile | None) -> ProfileRead:
    if not profile:
        return ProfileRead()
    best_colors = json.loads(profile.best_colors or "[]")
    avoid_colors = json.loads(profile.avoid_colors or "[]")
    insights = derive_profile_insights(profile.undertone, profile.season, profile.contrast_level, best_colors, avoid_colors)
    return ProfileRead(
        profile_id=profile.profile_id,
        full_name=profile.full_name,
        phone_number=getattr(profile, "phone_number", ""),
        email=profile.user.email if getattr(profile, "user", None) else "",
        gender_identity=getattr(profile, "gender_identity", "women"),
        style_identity=profile.style_identity,
        bio=profile.bio,
        photo_path=profile.photo_path,
        undertone=insights["undertone"],
        season=insights["season"],
        contrast_level=insights["contrast_level"],
        best_colors=insights["best_colors"],
        avoid_colors=insights["avoid_colors"],
        recommended_neutrals=insights["recommended_neutrals"],
        accent_colors=insights["accent_colors"],
        metals=insights["metals"],
        style_guidance=insights["style_guidance"],
        validation_status=getattr(profile, "validation_status", "pending"),
        celebrity_inspiration=json.loads(getattr(profile, "celebrity_inspiration", "[]") or "[]"),
    )


@router.get("", response_model=ProfileRead)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.user_id).first()
    return _to_profile_read(profile)


@router.post("", response_model=ProfileRead)
def upsert_profile(
    full_name: str = Form(default=""),
    phone_number: str = Form(default=""),
    gender_identity: str = Form(default="women"),
    style_identity: str = Form(default="casual"),
    bio: str = Form(default=""),
    photo: UploadFile | None = File(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.user_id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.user_id)
        db.add(profile)

    cleaned_phone = re.sub(r"\D", "", phone_number or "")
    if cleaned_phone and len(cleaned_phone) != 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Phone number must contain exactly 10 digits.",
        )
    if cleaned_phone and cleaned_phone[0] not in "6789":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter a valid 10-digit mobile number.",
        )

    profile.full_name = full_name
    profile.phone_number = cleaned_phone
    profile.gender_identity = gender_identity
    profile.style_identity = style_identity
    profile.bio = bio

    if photo:
        suffix = Path(photo.filename or "profile.jpg").suffix or ".jpg"
        destination = PROFILE_UPLOAD_DIR / f"profile_{current_user.user_id}{suffix}"
        with destination.open("wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)
        validation = validate_profile_image(str(destination))
        if not validation["valid"]:
            if destination.exists():
                destination.unlink()
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=validation["message"],
            )
        analysis = analyze_profile_photo(str(destination))
        celebrity_seed = {
            "Soft Autumn": ["Sonam Kapoor", "Deepika Padukone"],
            "Deep Autumn": ["Bipasha Basu", "Tabu"],
            "Soft Summer": ["Alia Bhatt", "Anushka Sharma"],
            "Cool Winter": ["Aishwarya Rai", "Sobhita Dhulipala"],
        }
        profile.photo_path = str(destination.resolve())
        profile.undertone = analysis["undertone"]
        profile.season = analysis["season"]
        profile.contrast_level = analysis["contrast_level"]
        profile.best_colors = serialize_color_list(analysis["best_colors"])
        profile.avoid_colors = serialize_color_list(analysis["avoid_colors"])
        profile.validation_status = validation["code"]
        profile.celebrity_inspiration = json.dumps(celebrity_seed.get(analysis["season"], ["Zendaya", "Priyanka Chopra"]))
        current_user.profile_photo = profile.photo_path

    db.commit()
    db.refresh(profile)
    return _to_profile_read(profile)

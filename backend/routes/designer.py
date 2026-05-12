import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.database.models import DesignerClient, DesignerRecommendation, User, UserProfile, WardrobeItem
from backend.dependencies import require_roles
from backend.schemas import (
    DesignerClientCreate,
    DesignerClientRead,
    DesignerDashboardRead,
    DesignerRecommendationCreate,
    DesignerRecommendationRead,
)


router = APIRouter(prefix="/designer", tags=["Designer"])


def _client_read(db: Session, link: DesignerClient) -> DesignerClientRead:
    profile = db.query(UserProfile).filter(UserProfile.user_id == link.client_user_id).first()
    wardrobe_count = db.query(WardrobeItem).filter(WardrobeItem.user_id == link.client_user_id).count()
    return DesignerClientRead(
        link_id=link.link_id,
        client_user_id=link.client_user_id,
        client_email=link.client.email,
        client_name=profile.full_name if profile else "",
        style_identity=profile.style_identity if profile else "casual",
        wardrobe_count=wardrobe_count,
        created_at=link.created_at,
    )


def _recommendation_read(entry: DesignerRecommendation) -> DesignerRecommendationRead:
    return DesignerRecommendationRead(
        recommendation_id=entry.recommendation_id,
        designer_id=entry.designer_id,
        user_id=entry.user_id,
        title=entry.title,
        notes=entry.notes,
        moodboard=json.loads(entry.moodboard or "[]"),
        schedule_for=entry.schedule_for,
        created_at=entry.created_at,
    )


@router.get("/dashboard", response_model=DesignerDashboardRead)
def designer_dashboard(
    current_user: User = Depends(require_roles("designer")),
    db: Session = Depends(get_db),
):
    clients = (
        db.query(DesignerClient)
        .filter(DesignerClient.designer_id == current_user.user_id)
        .order_by(DesignerClient.created_at.desc())
        .all()
    )
    recommendations = (
        db.query(DesignerRecommendation)
        .filter(DesignerRecommendation.designer_id == current_user.user_id)
        .order_by(DesignerRecommendation.created_at.desc())
        .limit(12)
        .all()
    )
    return DesignerDashboardRead(
        total_clients=len(clients),
        total_recommendations=len(recommendations),
        pending_schedules=sum(1 for item in recommendations if item.schedule_for),
        clients=[_client_read(db, link) for link in clients],
        recommendations=[_recommendation_read(item) for item in recommendations],
    )


@router.post("/clients", response_model=DesignerClientRead)
def add_client(
    payload: DesignerClientCreate,
    current_user: User = Depends(require_roles("designer")),
    db: Session = Depends(get_db),
):
    client = db.query(User).filter(User.email == payload.client_email).first()
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client account not found")
    if client.user_id == current_user.user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Designers cannot add themselves as clients")
    existing = (
        db.query(DesignerClient)
        .filter(DesignerClient.designer_id == current_user.user_id, DesignerClient.client_user_id == client.user_id)
        .first()
    )
    if existing:
        return _client_read(db, existing)

    link = DesignerClient(designer_id=current_user.user_id, client_user_id=client.user_id)
    db.add(link)
    db.commit()
    db.refresh(link)
    return _client_read(db, link)


@router.get("/clients", response_model=list[DesignerClientRead])
def list_clients(
    current_user: User = Depends(require_roles("designer")),
    db: Session = Depends(get_db),
):
    links = (
        db.query(DesignerClient)
        .filter(DesignerClient.designer_id == current_user.user_id)
        .order_by(DesignerClient.created_at.desc())
        .all()
    )
    return [_client_read(db, link) for link in links]


@router.post("/recommendations", response_model=DesignerRecommendationRead)
def create_recommendation(
    payload: DesignerRecommendationCreate,
    current_user: User = Depends(require_roles("designer")),
    db: Session = Depends(get_db),
):
    client_link = (
        db.query(DesignerClient)
        .filter(DesignerClient.designer_id == current_user.user_id, DesignerClient.client_user_id == payload.user_id)
        .first()
    )
    if not client_link:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only create recommendations for your clients")

    entry = DesignerRecommendation(
        designer_id=current_user.user_id,
        user_id=payload.user_id,
        title=payload.title,
        notes=payload.notes,
        moodboard=json.dumps(payload.moodboard),
        schedule_for=payload.schedule_for,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _recommendation_read(entry)

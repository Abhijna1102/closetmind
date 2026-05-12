from datetime import date, datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.database import Base


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(40), default="user", nullable=False)
    profile_photo: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    style_preferences: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    wardrobe_items = relationship("WardrobeItem", back_populates="user", cascade="all, delete-orphan")
    memories = relationship("AgentMemory", back_populates="user", cascade="all, delete-orphan")
    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    designer_clients = relationship(
        "DesignerClient",
        back_populates="designer",
        foreign_keys="DesignerClient.designer_id",
        cascade="all, delete-orphan",
    )
    client_designers = relationship(
        "DesignerClient",
        back_populates="client",
        foreign_keys="DesignerClient.client_user_id",
        cascade="all, delete-orphan",
    )
    designer_recommendations = relationship(
        "DesignerRecommendation",
        back_populates="designer",
        foreign_keys="DesignerRecommendation.designer_id",
        cascade="all, delete-orphan",
    )
    received_recommendations = relationship(
        "DesignerRecommendation",
        back_populates="client",
        foreign_keys="DesignerRecommendation.user_id",
        cascade="all, delete-orphan",
    )


class WardrobeItem(Base):
    __tablename__ = "wardrobe_items"

    item_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str] = mapped_column(String(100), nullable=False)
    style: Mapped[str] = mapped_column(String(100), nullable=False)
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    label: Mapped[str] = mapped_column(String(150), nullable=False)
    category_group: Mapped[str] = mapped_column(String(40), default="western", nullable=False)
    season: Mapped[str] = mapped_column(String(80), default="all-season", nullable=False)
    fabric: Mapped[str] = mapped_column(String(80), default="unknown", nullable=False)
    tags: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    is_favorite: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="wardrobe_items")


class AgentMemory(Base):
    __tablename__ = "agent_memories"

    memory_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    occasion: Mapped[str] = mapped_column(String(120), nullable=False)
    style_preference: Mapped[str] = mapped_column(String(120), nullable=False)
    weather_summary: Mapped[str] = mapped_column(Text, nullable=False)
    outfit_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="memories")


class OutfitHistory(Base):
    __tablename__ = "outfit_history"

    history_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    worn_on: Mapped[date] = mapped_column(nullable=False, index=True)
    occasion: Mapped[str] = mapped_column(String(120), nullable=False)
    style_preference: Mapped[str] = mapped_column(String(120), nullable=False)
    top_item_id: Mapped[int | None] = mapped_column(ForeignKey("wardrobe_items.item_id"), nullable=True)
    bottom_item_id: Mapped[int | None] = mapped_column(ForeignKey("wardrobe_items.item_id"), nullable=True)
    shoes_item_id: Mapped[int | None] = mapped_column(ForeignKey("wardrobe_items.item_id"), nullable=True)
    accessory_item_ids: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class UserProfile(Base):
    __tablename__ = "user_profiles"

    profile_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    phone_number: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    gender_identity: Mapped[str] = mapped_column(String(50), default="women", nullable=False)
    style_identity: Mapped[str] = mapped_column(String(100), default="casual", nullable=False)
    bio: Mapped[str] = mapped_column(Text, default="", nullable=False)
    photo_path: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    undertone: Mapped[str] = mapped_column(String(50), default="neutral", nullable=False)
    season: Mapped[str] = mapped_column(String(100), default="Soft Autumn", nullable=False)
    contrast_level: Mapped[str] = mapped_column(String(50), default="medium", nullable=False)
    best_colors: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    avoid_colors: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    validation_status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)
    celebrity_inspiration: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="profile")


class DesignerClient(Base):
    __tablename__ = "designer_clients"

    link_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    designer_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    client_user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    designer = relationship("User", back_populates="designer_clients", foreign_keys=[designer_id])
    client = relationship("User", back_populates="client_designers", foreign_keys=[client_user_id])


class DesignerRecommendation(Base):
    __tablename__ = "designer_recommendations"

    recommendation_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    designer_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), default="Curated Look", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    moodboard: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    schedule_for: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    designer = relationship("User", back_populates="designer_recommendations", foreign_keys=[designer_id])
    client = relationship("User", back_populates="received_recommendations", foreign_keys=[user_id])

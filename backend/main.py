from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text

from backend.config import UPLOAD_DIR, settings
from backend.database.database import Base, engine
from backend.routes.assistant import router as assistant_router
from backend.routes.auth import router as auth_router
from backend.routes.designer import router as designer_router
from backend.routes.outfit import router as outfit_router
from backend.routes.profile import router as profile_router
from backend.routes.wardrobe import router as wardrobe_router


Base.metadata.create_all(bind=engine)


def _run_startup_migrations():
    inspector = inspect(engine)
    def add_column_if_missing(table_name: str, column_name: str, sql: str):
        if table_name in inspector.get_table_names():
            columns = {column["name"] for column in inspector.get_columns(table_name)}
            if column_name not in columns:
                with engine.begin() as connection:
                    connection.execute(text(sql))

    if "user_profiles" in inspector.get_table_names():
        add_column_if_missing("user_profiles", "gender_identity", "ALTER TABLE user_profiles ADD COLUMN gender_identity VARCHAR(40) NOT NULL DEFAULT 'women'")
        add_column_if_missing("user_profiles", "phone_number", "ALTER TABLE user_profiles ADD COLUMN phone_number VARCHAR(30) NOT NULL DEFAULT ''")
        add_column_if_missing("user_profiles", "validation_status", "ALTER TABLE user_profiles ADD COLUMN validation_status VARCHAR(40) NOT NULL DEFAULT 'pending'")
        add_column_if_missing("user_profiles", "celebrity_inspiration", "ALTER TABLE user_profiles ADD COLUMN celebrity_inspiration TEXT NOT NULL DEFAULT '[]'")
    if "users" in inspector.get_table_names():
        add_column_if_missing("users", "role", "ALTER TABLE users ADD COLUMN role VARCHAR(40) NOT NULL DEFAULT 'user'")
        add_column_if_missing("users", "profile_photo", "ALTER TABLE users ADD COLUMN profile_photo VARCHAR(500) NOT NULL DEFAULT ''")
        add_column_if_missing("users", "style_preferences", "ALTER TABLE users ADD COLUMN style_preferences TEXT NOT NULL DEFAULT ''")
    if "wardrobe_items" in inspector.get_table_names():
        add_column_if_missing("wardrobe_items", "category_group", "ALTER TABLE wardrobe_items ADD COLUMN category_group VARCHAR(40) NOT NULL DEFAULT 'western'")
        add_column_if_missing("wardrobe_items", "season", "ALTER TABLE wardrobe_items ADD COLUMN season VARCHAR(80) NOT NULL DEFAULT 'all-season'")
        add_column_if_missing("wardrobe_items", "fabric", "ALTER TABLE wardrobe_items ADD COLUMN fabric VARCHAR(80) NOT NULL DEFAULT 'unknown'")
        add_column_if_missing("wardrobe_items", "tags", "ALTER TABLE wardrobe_items ADD COLUMN tags TEXT NOT NULL DEFAULT '[]'")
        add_column_if_missing("wardrobe_items", "is_favorite", "ALTER TABLE wardrobe_items ADD COLUMN is_favorite INTEGER NOT NULL DEFAULT 0")


_run_startup_migrations()

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/storage", StaticFiles(directory=str(UPLOAD_DIR.parent)), name="storage")


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}


app.include_router(auth_router)
app.include_router(wardrobe_router)
app.include_router(outfit_router)
app.include_router(profile_router)
app.include_router(assistant_router)
app.include_router(designer_router)

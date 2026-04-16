from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.database import Base, engine, get_db, check_connection
from app.models import User, AppSettings
from app.core.security import hash_password

# Routers
from app.routes.auth      import router as auth_router
from app.routes.dashboard import router as dashboard_router
from app.routes.pages     import router as pages_router
from app.routes.posts     import router as posts_router
from app.routes.users     import router as users_router
from app.routes.settings  import router as settings_router
from app.routes.webhook   import router as webhook_router

settings = get_settings()


def seed_db():
    """Insert demo users and default settings if tables are empty."""
    db = next(get_db())
    try:
        # Seed users
        if db.query(User).count() == 0:
            admin = User(
                username="demo_admin",
                password=hash_password("admin123"),
                role="super_admin",
                active=1,
            )
            owner = User(
                username="demo_owner",
                password=hash_password("owner123"),
                role="page_owner",
                active=1,
            )
            db.add_all([admin, owner])
            db.commit()
            print("[SEED] Demo users created.")

        # Seed settings
        if db.query(AppSettings).count() == 0:
            db.add(AppSettings(
                id=1,
                webhook_url="https://yourdomain.com/webhook",
                verify_token="mytoken123",
                bot_api_url="http://localhost:8000/generate-reply",
            ))
            db.commit()
            print("[SEED] Default settings created.")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──
    print("[DB] Connecting to Oracle…")
    if check_connection():
        print("[DB] Oracle connected ✓")
        Base.metadata.create_all(bind=engine)  # Create tables if missing
        print("[DB] Tables ready ✓")
        seed_db()
    else:
        print("[DB] ⚠ Oracle connection failed — check .env")
    yield
    # ── Shutdown ──
    print("[App] Shutting down.")


app = FastAPI(
    title="Engage360 API",
    description="FastAPI backend for Engage360 Admin — Oracle DB",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth_router,      prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(pages_router,     prefix="/api")
app.include_router(posts_router,     prefix="/api")
app.include_router(users_router,     prefix="/api")
app.include_router(settings_router,  prefix="/api")
app.include_router(webhook_router,   prefix="/api")   # public — no JWT needed


@app.get("/health")
def health():
    return {"status": "ok", "db": "oracle", "framework": "fastapi"}


@app.get("/")
def root():
    return {"message": "Engage360 API — visit /docs for Swagger UI"}

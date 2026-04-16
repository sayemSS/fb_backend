import uuid
import json
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text, Table, Numeric, event
from sqlalchemy.orm import relationship

from app.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


# ── User ─────────────────────────────────────────────────
class User(Base):
    __tablename__ = "FAR_USERS"

    id         = Column(String(36),  primary_key=True, default=new_uuid)
    username   = Column(String(100), nullable=False, unique=True)
    password   = Column(String(200), nullable=False)
    role       = Column(String(20),  nullable=False, default="page_owner")
    active     = Column(Numeric(1),  nullable=False, default=1)
    created_at = Column(DateTime,    nullable=False, default=now_utc)

    assigned_pages = relationship(
        "Page",
        secondary="FAR_USER_PAGES",
        back_populates="assigned_users",
    )

    @property
    def is_active(self) -> bool:
        return bool(self.active)

    @property
    def is_super_admin(self) -> bool:
        return self.role == "super_admin"


# ── User <-> Page (M2M) ───────────────────────────────────
user_pages = Table(
    "FAR_USER_PAGES",
    Base.metadata,
    Column("user_id", String(36), ForeignKey("FAR_USERS.id", ondelete="CASCADE"), primary_key=True),
    Column("page_id", String(36), ForeignKey("FAR_PAGES.id", ondelete="CASCADE"), primary_key=True),
)


# ── Page ─────────────────────────────────────────────────
class Page(Base):
    __tablename__ = "FAR_PAGES"

    id              = Column(String(36),  primary_key=True, default=new_uuid)
    fb_id           = Column(String(100), nullable=False, unique=True)
    name            = Column(String(255), nullable=False)
    access_token    = Column(Text,        nullable=False)
    description     = Column(Text,        nullable=True)
    about           = Column(Text,        nullable=True)
    category        = Column(String(100), nullable=True, default="Other")
    phone           = Column(String(50),  nullable=True)
    website         = Column(String(500), nullable=True)
    address         = Column(Text,        nullable=True)
    payment_info    = Column(Text,        nullable=True)
    additional_info = Column(Text,        nullable=True)
    owner_id        = Column(String(36),  ForeignKey("FAR_USERS.id", ondelete="SET NULL"), nullable=True)
    active          = Column(Numeric(1),  nullable=False, default=1)
    created_at      = Column(DateTime,    nullable=False, default=now_utc)

    owner          = relationship("User", foreign_keys=[owner_id])
    assigned_users = relationship("User", secondary="FAR_USER_PAGES", back_populates="assigned_pages")
    posts          = relationship("Post", back_populates="page", cascade="all, delete-orphan")

    @property
    def is_active(self) -> bool:
        return bool(self.active)


# ── Post ─────────────────────────────────────────────────
class Post(Base):
    __tablename__ = "FAR_POSTS"

    id              = Column(String(36),  primary_key=True, default=new_uuid)
    fb_id           = Column(String(100), nullable=False)
    page_id         = Column(String(36),  ForeignKey("FAR_PAGES.id", ondelete="CASCADE"), nullable=False)
    content         = Column(Text,        nullable=True)
    has_media       = Column(Numeric(1),  nullable=False, default=0)
    # Oracle has no JSON column — store as CLOB, serialize manually
    photos_json     = Column("PHOTOS", Text, nullable=True)
    faqs_json       = Column("FAQS",   Text, nullable=True)
    payment_info    = Column(Text,        nullable=True)
    additional_info = Column(Text,        nullable=True)
    code            = Column(String(3),   nullable=False, default="200")
    active          = Column(Numeric(1),  nullable=False, default=1)
    created_at      = Column(DateTime,    nullable=False, default=now_utc)

    page = relationship("Page", back_populates="posts")

    # ── JSON helpers ──────────────────────────────────────
    @property
    def photos(self) -> list:
        try:
            return json.loads(self.photos_json) if self.photos_json else []
        except Exception:
            return []

    @photos.setter
    def photos(self, value: list) -> None:
        self.photos_json = json.dumps(value or [], ensure_ascii=False)

    @property
    def faqs(self) -> list:
        try:
            return json.loads(self.faqs_json) if self.faqs_json else []
        except Exception:
            return []

    @faqs.setter
    def faqs(self, value: list) -> None:
        self.faqs_json = json.dumps(value or [], ensure_ascii=False)

    @property
    def is_active(self) -> bool:
        return bool(self.active)

    @property
    def has_media_bool(self) -> bool:
        return bool(self.has_media)


# ── Settings (single row, id=1) ───────────────────────────
class AppSettings(Base):
    __tablename__ = "FAR_SETTINGS"

    id           = Column(Integer,     primary_key=True, default=1)
    webhook_url  = Column(String(500), nullable=False, default="https://yourdomain.com/webhook")
    verify_token = Column(String(100), nullable=False, default="mytoken123")
    bot_api_url  = Column(String(500), nullable=False, default="http://localhost:8000/generate-reply")

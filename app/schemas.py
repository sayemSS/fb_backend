from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


# ── Auth ──────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    token: str
    role: str
    user_id: str
    username: str


# ── FAQ ───────────────────────────────────────────────────
class FAQ(BaseModel):
    q: str
    a: str


# ── Page ─────────────────────────────────────────────────
class PageCreate(BaseModel):
    fb_id: str
    name: str
    access_token: str
    description: Optional[str] = ""
    about: Optional[str] = ""
    category: Optional[str] = "Other"
    phone: Optional[str] = ""
    website: Optional[str] = ""
    address: Optional[str] = ""
    payment_info: Optional[str] = ""
    additional_info: Optional[str] = ""
    owner_id: Optional[str] = None
    active: Optional[bool] = True


class PageUpdate(BaseModel):
    fb_id: Optional[str] = None
    name: Optional[str] = None
    access_token: Optional[str] = None   # omit to keep existing
    description: Optional[str] = None
    about: Optional[str] = None
    category: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    address: Optional[str] = None
    payment_info: Optional[str] = None
    additional_info: Optional[str] = None
    owner_id: Optional[str] = None
    active: Optional[bool] = None


class PageOut(BaseModel):
    id: str = Field(alias="_id")
    fb_id: str
    name: str
    description: Optional[str]
    about: Optional[str]
    category: Optional[str]
    phone: Optional[str]
    website: Optional[str]
    address: Optional[str]
    payment_info: Optional[str]
    additional_info: Optional[str]
    owner_id: Optional[str]
    owner_name: Optional[str]
    active: bool
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class ToggleRequest(BaseModel):
    active: bool


# ── Post ─────────────────────────────────────────────────
class PostCreate(BaseModel):
    fb_id: str
    page_id: str
    content: Optional[str] = ""
    has_media: Optional[bool] = False
    photos: Optional[List[str]] = []
    faqs: Optional[List[FAQ]] = []
    payment_info: Optional[str] = ""
    additional_info: Optional[str] = ""
    code: Optional[str] = "200"
    active: Optional[bool] = True


class PostUpdate(BaseModel):
    fb_id: Optional[str] = None
    page_id: Optional[str] = None
    content: Optional[str] = None
    has_media: Optional[bool] = None
    photos: Optional[List[str]] = None
    faqs: Optional[List[FAQ]] = None
    payment_info: Optional[str] = None
    additional_info: Optional[str] = None
    code: Optional[str] = None
    active: Optional[bool] = None


class PostOut(BaseModel):
    id: str = Field(alias="_id")
    fb_id: str
    page_id: str
    page_name: Optional[str] = None
    content: Optional[str]
    has_media: bool
    photos: List[str]
    faqs: List[FAQ]
    payment_info: Optional[str]
    additional_info: Optional[str]
    code: str
    active: bool
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


# ── User ─────────────────────────────────────────────────
class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "page_owner"
    active: Optional[bool] = True
    assigned_pages: Optional[List[str]] = []

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        if v not in ("super_admin", "page_owner"):
            raise ValueError("role must be super_admin or page_owner")
        return v


class UserUpdate(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None   # omit to keep existing
    role: Optional[str] = None
    active: Optional[bool] = None
    assigned_pages: Optional[List[str]] = None


class UserOut(BaseModel):
    id: str = Field(alias="_id")
    username: str
    role: str
    active: bool
    assigned_pages: List[str]
    assigned_pages_names: List[str]
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


# ── Settings ─────────────────────────────────────────────
class SettingsOut(BaseModel):
    webhook_url: str
    verify_token: str
    bot_api_url: str

    model_config = {"from_attributes": True}


class SettingsUpdate(BaseModel):
    bot_api_url: str


# ── Dashboard ────────────────────────────────────────────
class DashboardStats(BaseModel):
    total_pages: int
    total_posts: int
    active_pages: int
    total_users: Optional[int]
    recent_posts: List[PostOut]

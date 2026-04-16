from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_super_admin
from app.models import User, Page
from app.schemas import PageCreate, PageUpdate, PageOut, ToggleRequest

router = APIRouter(prefix="/pages", tags=["Pages"])


def _page_to_out(page: Page) -> PageOut:
    return PageOut.model_validate({
        "_id": page.id,
        "fb_id": page.fb_id,
        "name": page.name,
        "description": page.description or "",
        "about": page.about or "",
        "category": page.category or "Other",
        "phone": page.phone or "",
        "website": page.website or "",
        "address": page.address or "",
        "payment_info": page.payment_info or "",
        "additional_info": page.additional_info or "",
        "owner_id": page.owner_id,
        "owner_name": page.owner.username if page.owner else None,
        "active": page.is_active,
        "created_at": page.created_at,
    })


def _get_accessible_page(page_id: str, current_user: User, db: Session) -> Page:
    """Return page if user has access, else 404/403."""
    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    if not current_user.is_super_admin:
        owned_ids = [p.id for p in current_user.assigned_pages]
        if page_id not in owned_ids:
            raise HTTPException(status_code=403, detail="Access denied")
    return page


# ── GET /pages ────────────────────────────────────────────
@router.get("", response_model=List[PageOut])
def list_pages(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.is_super_admin:
        pages = db.query(Page).order_by(Page.created_at.desc()).all()
    else:
        pages = current_user.assigned_pages
    return [_page_to_out(p) for p in pages]


# ── GET /pages/{id} ───────────────────────────────────────
@router.get("/{page_id}", response_model=PageOut)
def get_page(
    page_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _page_to_out(_get_accessible_page(page_id, current_user, db))


# ── POST /pages ───────────────────────────────────────────
@router.post("", response_model=PageOut, status_code=201)
def create_page(
    body: PageCreate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    exists = db.query(Page).filter(Page.fb_id == body.fb_id).first()
    if exists:
        raise HTTPException(status_code=409, detail="fb_id already exists")

    page = Page(
        fb_id=body.fb_id,
        name=body.name,
        access_token=body.access_token,
        description=body.description,
        about=body.about,
        category=body.category,
        phone=body.phone,
        website=body.website,
        address=body.address,
        payment_info=body.payment_info,
        additional_info=body.additional_info,
        owner_id=body.owner_id,
        active=1 if body.active else 0,
    )
    db.add(page)

    # Assign to owner's page list
    if body.owner_id:
        owner = db.query(User).filter(User.id == body.owner_id).first()
        if owner:
            owner.assigned_pages.append(page)

    db.commit()
    db.refresh(page)
    return _page_to_out(page)


# ── PUT /pages/{id} ───────────────────────────────────────
@router.put("/{page_id}", response_model=PageOut)
def update_page(
    page_id: str,
    body: PageUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    page = _get_accessible_page(page_id, current_user, db)

    if body.fb_id           is not None: page.fb_id           = body.fb_id
    if body.name            is not None: page.name            = body.name
    if body.access_token    is not None: page.access_token    = body.access_token
    if body.description     is not None: page.description     = body.description
    if body.about           is not None: page.about           = body.about
    if body.category        is not None: page.category        = body.category
    if body.phone           is not None: page.phone           = body.phone
    if body.website         is not None: page.website         = body.website
    if body.address         is not None: page.address         = body.address
    if body.payment_info    is not None: page.payment_info    = body.payment_info
    if body.additional_info is not None: page.additional_info = body.additional_info
    if body.active          is not None: page.active          = 1 if body.active else 0

    # Only super admin can change owner
    if current_user.is_super_admin and body.owner_id is not None:
        page.owner_id = body.owner_id or None

    db.commit()
    db.refresh(page)
    return _page_to_out(page)


# ── PATCH /pages/{id}/toggle ──────────────────────────────
@router.patch("/{page_id}/toggle", response_model=PageOut)
def toggle_page(
    page_id: str,
    body: ToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    page = _get_accessible_page(page_id, current_user, db)
    page.active = 1 if body.active else 0
    db.commit()
    db.refresh(page)
    return _page_to_out(page)


# ── DELETE /pages/{id} ───────────────────────────────────
@router.delete("/{page_id}", status_code=204)
def delete_page(
    page_id: str,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    db.delete(page)
    db.commit()

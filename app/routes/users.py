from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_super_admin
from app.models import User, Page
from app.schemas import UserCreate, UserUpdate, UserOut
from app.core.security import hash_password

router = APIRouter(prefix="/users", tags=["Users"])


def _user_to_out(user: User, db: Session) -> UserOut:
    page_ids   = [p.id for p in user.assigned_pages]
    page_names = [p.name for p in user.assigned_pages]
    return UserOut.model_validate({
        "_id": user.id,
        "username": user.username,
        "role": user.role,
        "active": user.is_active,
        "assigned_pages": page_ids,
        "assigned_pages_names": page_names,
        "created_at": user.created_at,
    })


# ── GET /users ────────────────────────────────────────────
@router.get("", response_model=List[UserOut])
def list_users(
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [_user_to_out(u, db) for u in users]


# ── GET /users/{id} ───────────────────────────────────────
@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: str,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_to_out(user, db)


# ── POST /users ───────────────────────────────────────────
@router.post("", response_model=UserOut, status_code=201)
def create_user(
    body: UserCreate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    exists = db.query(User).filter(User.username == body.username).first()
    if exists:
        raise HTTPException(status_code=409, detail="Username already taken")

    user = User(
        username=body.username,
        password=hash_password(body.password),
        role=body.role,
        active=1 if body.active else 0,
    )
    db.add(user)
    db.flush()  # get user.id before commit

    # Assign pages
    if body.role == "page_owner" and body.assigned_pages:
        pages = db.query(Page).filter(Page.id.in_(body.assigned_pages)).all()
        user.assigned_pages = pages

    db.commit()
    db.refresh(user)
    return _user_to_out(user, db)


# ── PUT /users/{id} ───────────────────────────────────────
@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    body: UserUpdate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if body.username is not None: user.username = body.username
    if body.password is not None: user.password = hash_password(body.password)
    if body.role     is not None: user.role     = body.role
    if body.active   is not None: user.active   = 1 if body.active else 0

    if body.assigned_pages is not None:
        if user.role == "page_owner":
            pages = db.query(Page).filter(Page.id.in_(body.assigned_pages)).all()
            user.assigned_pages = pages
        else:
            user.assigned_pages = []

    db.commit()
    db.refresh(user)
    return _user_to_out(user, db)


# ── DELETE /users/{id} ────────────────────────────────────
@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: str,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Page, Post
from app.schemas import PostCreate, PostUpdate, PostOut, ToggleRequest

router = APIRouter(prefix="/posts", tags=["Posts"])


def _post_to_out(post: Post) -> PostOut:
    return PostOut.model_validate({
        "_id": post.id,
        "fb_id": post.fb_id,
        "page_id": post.page_id,
        "page_name": post.page.name if post.page else "Unknown",
        "content": post.content or "",
        "has_media": post.has_media_bool,
        "photos": post.photos or [],
        "faqs": post.faqs or [],
        "payment_info": post.payment_info or "",
        "additional_info": post.additional_info or "",
        "code": post.code,
        "active": post.is_active,
        "created_at": post.created_at,
    })


def _owned_page_ids(user: User) -> List[str]:
    return [p.id for p in user.assigned_pages]


def _assert_page_access(page_id: str, user: User, db: Session) -> Page:
    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise HTTPException(status_code=400, detail="Invalid page_id")
    if not user.is_super_admin and page_id not in _owned_page_ids(user):
        raise HTTPException(status_code=403, detail="Access denied to this page")
    return page


# ── GET /posts ────────────────────────────────────────────
@router.get("", response_model=List[PostOut])
def list_posts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Post)
    if not current_user.is_super_admin:
        owned = _owned_page_ids(current_user)
        if not owned:
            return []
        q = q.filter(Post.page_id.in_(owned))
    posts = q.order_by(Post.created_at.desc()).all()
    return [_post_to_out(p) for p in posts]


# ── GET /posts/{id} ───────────────────────────────────────
@router.get("/{post_id}", response_model=PostOut)
def get_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if not current_user.is_super_admin and post.page_id not in _owned_page_ids(current_user):
        raise HTTPException(status_code=403, detail="Access denied")
    return _post_to_out(post)


# ── POST /posts ───────────────────────────────────────────
@router.post("", response_model=PostOut, status_code=201)
def create_post(
    body: PostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _assert_page_access(body.page_id, current_user, db)

    post = Post(
        fb_id=body.fb_id,
        page_id=body.page_id,
        content=body.content,
        has_media=1 if body.has_media else 0,
        photos=body.photos if body.has_media else [],
        faqs=[f.model_dump() for f in (body.faqs or [])],
        payment_info=body.payment_info,
        additional_info=body.additional_info,
        code=body.code or "200",
        active=1 if body.active else 0,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return _post_to_out(post)


# ── PUT /posts/{id} ───────────────────────────────────────
@router.put("/{post_id}", response_model=PostOut)
def update_post(
    post_id: str,
    body: PostUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if not current_user.is_super_admin and post.page_id not in _owned_page_ids(current_user):
        raise HTTPException(status_code=403, detail="Access denied")

    if body.fb_id           is not None: post.fb_id           = body.fb_id
    if body.content         is not None: post.content         = body.content
    if body.payment_info    is not None: post.payment_info    = body.payment_info
    if body.additional_info is not None: post.additional_info = body.additional_info
    if body.code            is not None: post.code            = body.code
    if body.active          is not None: post.active          = 1 if body.active else 0
    if body.has_media       is not None:
        post.has_media = 1 if body.has_media else 0
        if not body.has_media:
            post.photos = []
    if body.photos          is not None: post.photos          = body.photos
    if body.faqs            is not None: post.faqs            = [f.model_dump() for f in body.faqs]

    if body.page_id is not None:
        _assert_page_access(body.page_id, current_user, db)
        post.page_id = body.page_id

    db.commit()
    db.refresh(post)
    return _post_to_out(post)


# ── PATCH /posts/{id}/toggle ──────────────────────────────
@router.patch("/{post_id}/toggle", response_model=PostOut)
def toggle_post(
    post_id: str,
    body: ToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if not current_user.is_super_admin and post.page_id not in _owned_page_ids(current_user):
        raise HTTPException(status_code=403, detail="Access denied")
    post.active = 1 if body.active else 0
    db.commit()
    db.refresh(post)
    return _post_to_out(post)


# ── DELETE /posts/{id} ───────────────────────────────────
@router.delete("/{post_id}", status_code=204)
def delete_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if not current_user.is_super_admin and post.page_id not in _owned_page_ids(current_user):
        raise HTTPException(status_code=403, detail="Access denied")
    db.delete(post)
    db.commit()

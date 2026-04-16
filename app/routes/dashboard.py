from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Page, Post
from app.schemas import DashboardStats, PostOut

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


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


@router.get("/stats", response_model=DashboardStats)
def get_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.is_super_admin:
        total_pages  = db.query(Page).count()
        total_posts  = db.query(Post).count()
        active_pages = db.query(Page).filter(Page.active == 1).count()
        total_users  = db.query(User).count()

        recent = (
            db.query(Post)
            .order_by(Post.created_at.desc())
            .limit(6)
            .all()
        )
        return DashboardStats(
            total_pages=total_pages,
            total_posts=total_posts,
            active_pages=active_pages,
            total_users=total_users,
            recent_posts=[_post_to_out(p) for p in recent],
        )
    else:
        # Scoped to assigned pages only
        owned_ids = [p.id for p in current_user.assigned_pages]

        total_pages  = len(owned_ids)
        total_posts  = db.query(Post).filter(Post.page_id.in_(owned_ids)).count() if owned_ids else 0
        active_pages = db.query(Page).filter(Page.id.in_(owned_ids), Page.active == 1).count() if owned_ids else 0

        recent = (
            db.query(Post)
            .filter(Post.page_id.in_(owned_ids))
            .order_by(Post.created_at.desc())
            .limit(6)
            .all()
        ) if owned_ids else []

        return DashboardStats(
            total_pages=total_pages,
            total_posts=total_posts,
            active_pages=active_pages,
            total_users=None,
            recent_posts=[_post_to_out(p) for p in recent],
        )

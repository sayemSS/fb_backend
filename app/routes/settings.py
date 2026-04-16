from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_super_admin
from app.models import User, AppSettings
from app.schemas import SettingsOut, SettingsUpdate

router = APIRouter(prefix="/settings", tags=["Settings"])


def _get_or_create_settings(db: Session) -> AppSettings:
    settings = db.query(AppSettings).filter(AppSettings.id == 1).first()
    if not settings:
        settings = AppSettings(id=1)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.get("", response_model=SettingsOut)
def get_settings(
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    return _get_or_create_settings(db)


@router.put("", response_model=SettingsOut)
def update_settings(
    body: SettingsUpdate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    settings = _get_or_create_settings(db)
    settings.bot_api_url = body.bot_api_url
    db.commit()
    db.refresh(settings)
    return settings

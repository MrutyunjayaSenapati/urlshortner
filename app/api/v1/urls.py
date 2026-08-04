from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.core.rate_limit import rate_limit
from app.db.session import get_db
from app.models.user import User
from app.schemas.url import UrlCreate, UrlRead
from app.services.url_service import UrlService

router = APIRouter(prefix="/urls", tags=["urls"])


@router.post("", response_model=UrlRead, status_code=201)
@rate_limit("30/minute")
def create_short_url(
    request: Request,
    data: UrlCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return UrlService(db).create_short_url(
        current_user,
        str(data.original_url),
        custom_alias=data.custom_alias,
        expires_at=data.expires_at,
    )


@router.get("", response_model=list[UrlRead])
def list_urls(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return UrlService(db).list_user_urls(current_user)


@router.delete("/{url_id}", status_code=204)
def delete_url(
    url_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    UrlService(db).delete_url(current_user, url_id)

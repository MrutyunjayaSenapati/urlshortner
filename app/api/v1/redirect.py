from fastapi import APIRouter, Depends, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.url_service import UrlService

router = APIRouter(tags=["redirect"])


@router.get("/{short_code}", response_class=RedirectResponse)
def redirect_to_url(short_code: str, db: Session = Depends(get_db)):
    target = UrlService(db).get_redirect_target(short_code)
    return RedirectResponse(
        url=target, status_code=status.HTTP_307_TEMPORARY_REDIRECT
    )

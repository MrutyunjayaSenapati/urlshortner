from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.core.config import settings
from app.models.url import Url
from app.models.user import User
from app.repositories.url_repository import UrlRepository
from app.schemas.url import UrlRead
from app.utils.codes import generate_short_code


def _now_utc_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class UrlService:
    def __init__(self, db):
        self.db = db
        self.repo = UrlRepository(db)

    def _to_read(self, url: Url) -> UrlRead:
        return UrlRead(
            id=url.id,
            user_id=url.user_id,
            original_url=url.original_url,
            short_code=url.short_code,
            short_url=f"{settings.public_base_url}/{url.short_code}",
            expires_at=url.expires_at,
            clicks=url.clicks,
            created_at=url.created_at,
        )

    def create_short_url(
        self,
        user: User,
        original_url: str,
        custom_alias: str | None = None,
        expires_at: datetime | None = None,
    ) -> UrlRead:
        if custom_alias:
            if self.repo.get_by_short_code(custom_alias):
                raise HTTPException(
                    status.HTTP_409_CONFLICT, "custom alias already in use"
                )
            code = custom_alias
        else:
            for _ in range(5):
                code = generate_short_code()
                if not self.repo.get_by_short_code(code):
                    break
            else:
                raise HTTPException(
                    status.HTTP_500_INTERNAL_SERVER_ERROR,
                    "could not generate a unique short code",
                )

        url = self.repo.create(user.id, original_url, code, expires_at)
        self.db.commit()
        self.db.refresh(url)
        return self._to_read(url)

    def get_redirect_target(self, short_code: str) -> str:
        url = self.repo.get_by_short_code(short_code)
        if not url:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, "short link not found"
            )
        if url.expires_at and url.expires_at < _now_utc_naive():
            raise HTTPException(
                status.HTTP_410_GONE, "short link has expired"
            )
        self.repo.increment_clicks(url.id)
        self.db.commit()
        return url.original_url

    def list_user_urls(self, user: User) -> list[UrlRead]:
        return [
            self._to_read(url) for url in self.repo.list_by_user(user.id)
        ]

    def delete_url(self, user: User, url_id: int) -> None:
        url = self.repo.get_by_id_and_user(url_id, user.id)
        if not url:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, "url not found"
            )
        self.repo.delete(url)
        self.db.commit()

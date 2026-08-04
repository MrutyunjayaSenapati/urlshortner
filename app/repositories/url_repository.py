from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.url import Url


class UrlRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_short_code(self, short_code: str) -> Url | None:
        stmt = select(Url).where(Url.short_code == short_code)
        return self.db.scalar(stmt)

    def get_by_id_and_user(self, url_id: int, user_id: int) -> Url | None:
        stmt = select(Url).where(Url.id == url_id, Url.user_id == user_id)
        return self.db.scalar(stmt)

    def list_by_user(self, user_id: int) -> list[Url]:
        stmt = select(Url).where(Url.user_id == user_id)
        return list(self.db.scalars(stmt))

    def create(
        self,
        user_id: int,
        original_url: str,
        short_code: str,
        expires_at=None,
    ) -> Url:
        url = Url(
            user_id=user_id,
            original_url=original_url,
            short_code=short_code,
            expires_at=expires_at,
        )
        self.db.add(url)
        return url

    def increment_clicks(self, url_id: int) -> None:
        stmt = (
            update(Url)
            .where(Url.id == url_id)
            .values(clicks=Url.clicks + 1)
        )
        self.db.execute(stmt)

    def delete(self, url: Url) -> None:
        self.db.delete(url)

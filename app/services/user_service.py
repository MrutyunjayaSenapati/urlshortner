from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserRead


class UserService:
    def __init__(self, db):
        self.db = db
        self.repo = UserRepository(db)

    def register(self, data: UserCreate) -> UserRead:
        if self.repo.get_by_email(data.email):
            raise HTTPException(
                status.HTTP_409_CONFLICT, "email already registered"
            )
        user = self.repo.create(data.email, hash_password(data.password))
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status.HTTP_409_CONFLICT, "email already registered"
            )
        self.db.refresh(user)
        return UserRead.model_validate(user)

    def authenticate(self, email: str, password: str) -> User:
        user = self.repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED, "incorrect email or password"
            )
        if not user.is_active:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, "account disabled"
            )
        return user

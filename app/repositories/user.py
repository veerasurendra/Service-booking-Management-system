from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def by_email(self, email: str):
        return self.db.scalar(
            select(User).where(User.email == email.lower(), User.is_deleted.is_(False))
        )

    def add(self, user: User):
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

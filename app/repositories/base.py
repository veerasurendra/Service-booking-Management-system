from typing import Generic, TypeVar

from sqlalchemy.orm import Session

T = TypeVar("T")


class BaseRepository(Generic[T]):
    def __init__(self, db: Session, model: type[T]):
        self.db, self.model = db, model

    def get(self, obj_id: int) -> T | None:
        return self.db.get(self.model, obj_id)

    def add(self, obj: T) -> T:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: T) -> None:
        setattr(obj, "is_deleted", True)
        self.db.commit()

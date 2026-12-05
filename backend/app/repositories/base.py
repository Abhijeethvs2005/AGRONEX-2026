import uuid
from typing import Any, Generic, List, Optional, Type, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError
from app.database.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """Generic SQLAlchemy repository providing common CRUD operations."""

    def __init__(self, model: Type[ModelT], db: Session) -> None:
        self.model = model
        self.db = db

    def get(self, record_id: Any) -> Optional[ModelT]:
        """Fetch a single record by primary key."""
        return self.db.get(self.model, record_id)

    def list(self, offset: int = 0, limit: int = 100) -> List[ModelT]:
        """Fetch a paginated list of records."""
        stmt = select(self.model).offset(offset).limit(limit)
        return list(self.db.scalars(stmt).all())

    def create(self, obj: ModelT) -> ModelT:
        """Persist a new model instance and refresh it."""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: ModelT) -> None:
        """Delete an existing model instance."""
        self.db.delete(obj)
        self.db.commit()


class UserOwnedRepository(BaseRepository[ModelT]):
    """Repository enforcing Supabase user_id ownership on farmer-specific records."""

    def __init__(self, model: Type[ModelT], db: Session, owner_field: str = "user_id") -> None:
        super().__init__(model, db)
        self.owner_field = owner_field

    def list_for_user(
        self,
        user_id: uuid.UUID,
        offset: int = 0,
        limit: int = 100,
    ) -> List[ModelT]:
        """Return only records belonging to the authenticated user_id."""
        owner_col = getattr(self.model, self.owner_field)
        stmt = select(self.model).where(owner_col == user_id).offset(offset).limit(limit)
        return list(self.db.scalars(stmt).all())

    def get_for_user(self, record_id: Any, user_id: uuid.UUID) -> Optional[ModelT]:
        """Fetch a record only if owned by user_id; returns None otherwise."""
        owner_col = getattr(self.model, self.owner_field)
        stmt = select(self.model).where(
            self.model.id == record_id,  # type: ignore[attr-defined]
            owner_col == user_id,
        )
        return self.db.scalar(stmt)

    def get_owned_or_raise(self, record_id: Any, user_id: uuid.UUID) -> ModelT:
        """Fetch a record and enforce ownership, distinguishing 404 vs 403."""
        record = self.get(record_id)
        if record is None:
            raise NotFoundError(f"{self.model.__name__} not found")
        if getattr(record, self.owner_field) != user_id:
            raise AuthorizationError("Access denied: record belongs to another farmer")
        return record

    def delete_for_user(self, record_id: Any, user_id: uuid.UUID) -> None:
        """Delete a record only after verifying user_id ownership."""
        record = self.get_owned_or_raise(record_id, user_id)
        self.delete(record)

from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.models.postal_code import PostalCode
from backend.app.schemas.postal_code import PostalCodeCreate, PostalCodeBase
from backend.app.repositories.base import BaseRepository


class PostalCodeRepository(BaseRepository[PostalCode, PostalCodeCreate, PostalCodeBase]):
    def get_by_code(self, db: Session, postal_code: str) -> PostalCode | None:
        stmt = select(PostalCode).where(PostalCode.postal_code == postal_code)
        return db.execute(stmt).scalar_one_or_none()

    def ensure_exists(
        self, db: Session, *, postal_code: str, city: str = "Unknown", state: str = "Unknown"
    ) -> PostalCode:
        existing = self.get_by_code(db, postal_code)
        if existing:
            return existing
        new_postal = PostalCode(
            postal_code=postal_code,
            city=city or "Unknown",
            state=state or "Unknown"
        )
        db.add(new_postal)
        db.flush()
        return new_postal


postal_code_repo = PostalCodeRepository(PostalCode)

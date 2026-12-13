import uuid
import datetime
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.models.transfer import Transfer
from backend.app.repositories.base import BaseRepository


class TransferRepository(BaseRepository[Transfer, dict, dict]):
    def get_by_idempotency_key(self, db: Session, key: str) -> Transfer | None:
        stmt = select(Transfer).where(Transfer.idempotency_key == key)
        return db.execute(stmt).scalar_one_or_none()

    def get_by_reference(self, db: Session, ref: str) -> Transfer | None:
        stmt = select(Transfer).where(Transfer.reference_number == ref)
        return db.execute(stmt).scalar_one_or_none()

    def create_transfer_intent(
        self,
        db: Session,
        *,
        source_account_id: uuid.UUID,
        destination_account_id: uuid.UUID,
        amount: Decimal,
        reference_number: str,
        idempotency_key: str,
        status: str = "INITIATED",
    ) -> Transfer:
        transfer = Transfer(
            source_account_id=source_account_id,
            destination_account_id=destination_account_id,
            amount=amount,
            reference_number=reference_number,
            idempotency_key=idempotency_key,
            status=status,
        )
        db.add(transfer)
        db.flush()
        return transfer

    def complete_transfer(
        self, db: Session, *, transfer: Transfer, completed_at: datetime.datetime | None = None
    ) -> Transfer:
        transfer.status = "COMPLETED"
        transfer.completed_at = completed_at or datetime.datetime.now(datetime.timezone.utc)
        db.add(transfer)
        db.flush()
        return transfer

    def fail_transfer(
        self, db: Session, *, transfer: Transfer, reason: str
    ) -> Transfer:
        transfer.status = "FAILED"
        transfer.failure_reason = reason
        db.add(transfer)
        db.flush()
        return transfer


transfer_repo = TransferRepository(Transfer)

from decimal import Decimal
from typing import List
from pydantic import BaseModel
from backend.app.schemas.transaction import TransactionResponse


class DashboardMetrics(BaseModel):
    total_customers: int
    total_accounts: int
    total_deposit_volume: Decimal
    total_withdrawal_volume: Decimal
    total_transfer_volume: Decimal
    total_active_loans: int
    total_loan_portfolio_value: Decimal
    recent_transactions: List[TransactionResponse]

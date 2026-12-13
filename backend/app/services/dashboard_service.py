from sqlalchemy.orm import Session
from backend.app.schemas.dashboard import DashboardMetrics
from backend.app.schemas.transaction import TransactionResponse
from backend.app.repositories.customer_repository import customer_repo
from backend.app.repositories.account_repository import account_repo
from backend.app.repositories.transaction_repository import transaction_repo
from backend.app.repositories.loan_repository import loan_repo


class DashboardService:
    """Aggregates executive banking performance and liquidity metrics."""

    def get_metrics(self, db: Session) -> DashboardMetrics:
        total_customers = customer_repo.count(db)
        total_accounts = account_repo.count(db)
        deposit_vol = transaction_repo.get_sum_by_types(
            db, ["DEPOSIT", "TRANSFER_CREDIT"]
        )
        withdrawal_vol = transaction_repo.get_sum_by_types(
            db, ["WITHDRAWAL", "TRANSFER_DEBIT"]
        )
        transfer_vol = transaction_repo.get_sum_by_types(db, ["TRANSFER_DEBIT"])

        active_loans, loan_portfolio_val = loan_repo.get_portfolio_summary(db)
        recent_txs = transaction_repo.get_recent(db, limit=10)

        return DashboardMetrics(
            total_customers=total_customers,
            total_accounts=total_accounts,
            total_deposit_volume=deposit_vol,
            total_withdrawal_volume=withdrawal_vol,
            total_transfer_volume=transfer_vol,
            total_active_loans=active_loans,
            total_loan_portfolio_value=loan_portfolio_val,
            recent_transactions=[
                TransactionResponse.model_validate(t) for t in recent_txs
            ],
        )


dashboard_service = DashboardService()
